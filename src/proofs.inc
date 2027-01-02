// Only elaborated inline calls may invoke translation code.
using Types=map<string,string>;
Types domains;
map<string,Macro> exprTemplates;
Env expressions, expressionOrigins, declarations;
map<string,string> conditionLanguages;

string langOf(const string& s)const{
    require(systems.count(s),"unknown system "+s);
    return systems.at(s).args[1].args[0].tag;
}
Tree syntax(Tree t,const string& l,const Types& vars){
    Frame frame(depth);tick();
    if(t.tag=="#substitute"){
        vector<Tree> args;
        for(auto& a:t.args.edit())args.push_back(syntax(move(a),l,vars));
        return syntaxOperation("Syntax.subst",args);
    }
    if(t.tag.compare(0,8,"#quoted:")==0){
        auto s=t.tag.substr(8);
        auto source=syntax(t.args[0],langOf(s),vars);
        auto image=syntaxObject(s,source);
        return keepSource(s,move(source),move(image));
    }
    if(t.tag.compare(0,8,"#inline:")==0)return runInline(move(t),l,vars);
    if(numeral(t))return t;
    if(!localOps.count(l)&&t.tag.rfind(l+".",0)==0&&!macros.count(t.tag))
        t.tag=t.tag.substr(l.size()+1);
    if(macros.count(l+"."+t.tag)&&visible(l+"."+t.tag))t.tag=l+"."+t.tag;
    if(t.args.empty()){
        if(vars.count(t.tag))return t;
        if(expressions.count(t.tag))return expressions.at(t.tag);
    }
    if(exprTemplates.count(t.tag)){
        require(!vars.count(t.tag),"shadowed template "+t.tag);
        for(auto& arg:t.args.edit())arg=syntax(move(arg),l,vars);
        return fillTemplate(exprTemplates.at(t.tag),t.tag,t.args,vars,false);
    }
    if(t.tag[0]=='$')throw runtime_error("unknown metavariable "+t.tag);
    if(t.args.empty()){
        auto name=localOps.count(l)&&t.tag.find('.')==string::npos?l+"."+t.tag:t.tag;
        if(!category(name).empty()||implicitName(l,t.tag))return Tree("@"+name);
    }
    auto hints=fieldHints(t);
    for(auto& a:t.args.edit())a=syntax(move(a),l,vars);
    if(macros.count(t.tag)&&!hints.empty())throw runtime_error("field annotation requires constructor");
    if(macros.count(t.tag))return expand(t.tag,t.args,vars,false);
    if(localOps.count(l)&&t.tag.find('.')==string::npos)t.tag=l+"."+t.tag;
    require(signature.count(t.tag),"unknown object or metavariable "+t.tag);
    resolveFields(t,vars,hints);
    return t;
}
struct Numerals { string zero,succ,type; };
map<string,Numerals> numerals;
void numeralDef(Parser& p,const string& system,const string& lang){
    p.expect("#");p.expect("nat");p.expect("=");
    auto ctor=[&]{
        auto h=p.reference();
        if(localOps.count(lang)&&h.find('.')==string::npos)h=lang+"."+h;
        require(signature.count(h)&&owner.at(h)==lang,"expected local numeral constructor "+h);
        return h;
    };
    auto zero=ctor();p.expect("|");auto succ=ctor();p.expect(";");
    const auto& z=signature.at(zero);
    const auto& f=signature.at(succ);
    require(!repeated.count(succ)&&z.second.empty()&&f.first==z.first&&f.second==vector<string>{z.first},
            "abbr nat requires Zero:T and S:T -> T");
    require(numerals.emplace(system,Numerals{zero,succ,z.first}).second,"duplicate abbr nat");
}
// Only visit object syntax, never parser tokens, proof references or program counters.
void expandNumbers(Tree& t,const string& system,const string& expected=""){
    if(numerals.empty())return;
    Frame frame(depth);
    auto it=numerals.find(system);
    if(numeral(t)){
        if(it==numerals.end()||expected=="nat")return;
        const auto& n=it->second;
        if(!expected.empty()&&!accepts(n.type,expected))return;
        if(t.tag.size()>3)throw Limit{};
        int count=stoi(t.tag);
        if(count>240)throw Limit{};
        t=Tree(n.zero);
        while(count--){tick();t=Tree(n.succ,{t});}
        return;
    }
    if(t.args.empty())return;
    bool quote=t.tag.compare(0,8,"#source:")==0;
    if(quote||t.tag.compare(0,8,"#inline:")==0){
        auto name=t.tag.substr(8);
        auto src=quote?name:endpoints.at(inlineGroup(name)).args[0].tag;
        const auto* params=functions.count(name)?&functions.at(name).args[1]:nullptr;
        size_t i=0;
        for(auto& a:t.args.edit()){
            auto ty=params&&i<params->args.size()?params->args[i].args[0].tag:string();
            expandNumbers(a,a.tag=="#actual"?system:src,ty);
            ++i;
        }
        return;
    }
    auto head=t.tag;
    if(it!=numerals.end()){
        auto& lang=owner.at(it->second.zero);
        if(localOps.count(lang)&&head.find('.')==string::npos)head=lang+"."+head;
    }
    const auto* params=exprTemplates.count(t.tag)?&exprTemplates.at(t.tag).params:
                       macros.count(t.tag)?&macros.at(t.tag).params:nullptr;
    auto sig=signature.find(head);
    for(size_t i=0;i<t.args.size();++i){
        string type;
        if(params&&i<params->args.size())type=params->args[i].args[0].tag;
        else if(sig!=signature.end()&&!segmented(head)&&validArity(head,t.args.size()))type=fieldType(head,t.args.size(),i);
        else if(t.tag!="#actual"&&numeral(t.args[i]))continue;
        expandNumbers(t.args.edit()[i],system,type);
    }
}
// Lower a substitution in a conclusion to an ordinary matched output and
// the same instance check used by handwritten rules. No new proof step.
void lowerInstances(Tree& t,const string& lang,Types& vars,Tree& pars,Tree& cond){
    Frame frame(depth);
    for(auto& child:t.args.edit())lowerInstances(child,lang,vars,pars,cond);
    if(t.tag!="#substitute")return;
    for(auto& a:t.args.edit())a=syntax(move(a),lang,vars);
    auto ty=sortOf(t.args[0],vars,lang,lang);
    auto id="$#result"+to_string(pars.args.size());
    vars[id]=ty;
    pars.args.emplace_back(id,vector<Tree>{Tree(ty)});
    Tree call("Syntax.instance",{t.args[0],t.args[1],t.args[2],Tree(id)});
    validateCall(call,vars);
    cond.args.push_back(move(call));
    t=Tree(id);
}
Tree object(Parser& p,const string& l,Types& vars,const string& system,const string& expected="",Tree* pars=nullptr,Tree* cond=nullptr){
    auto raw=p.expr();
    expandNumbers(raw,system,expected);
    if(pars)lowerInstances(raw,l,vars,*pars,*cond);
    if(numerals.count(system))p.checkHeight(raw);
    auto t=syntax(move(raw),l,vars);
    auto ty=sortOf(t,vars,l,l);
    require(inLanguage(ty,l),"expected object expression");
    return t;
}
#include "inline.inc"
void expressionDef(Parser& p){
    bool quoted=p.quoted();
    auto name=p.expressionName();
    Tree params;
    if(p.peek()=="("){
        params=p.params();
        require(!params.args.empty(),"empty template parameters");
    }
    p.expect(":");auto ty=p.reference(true);p.take(":");p.expect("=");
    require((quoted||name.find('.')==string::npos)&&!expressions.count(name)&&!exprTemplates.count(name),"invalid or duplicate expr "+name);
    require(sorts.count(ty),"unknown sort "+ty);
    auto l=sorts.at(ty);
    if(localOps.count(l))p.ops=localOps.at(l);
    if(!params.args.empty()){
        auto vars=parameters(params,l);
        auto body=inlineObject(p,l,vars,ty);
        p.expect(";");p.ops=ops;
        require(accepts(sortOf(body,vars,l,l),ty),"template result mismatch");
        bool binds=false;
        inspectTemplate(body,{},binds);
        exprTemplates.emplace(name,Macro{move(params),move(body),binds,ty});
        return;
    }
    Tree t;
    auto next=p.peek()=="translate"?p.qualify(p.tokens.at(p.pos+1).first):"";
    if(syntaxQuote(next)||syntaxOp(next)){
        ++p.pos;
        t=observe(p.expr());
        sortOf(t,{},l,l);
    }else if(functions.count(next)){
        ++p.pos;
        auto call=p.expr();
        auto group=call.tag.substr(0,call.tag.rfind('.'));
        require(endpoints.count(group)&&(ty=="nat"||langOf(endpoints.at(group).args[1].tag)==l),
                "translation target language mismatch");
        t=observe(call);
        sortOf(t,{},l,l);
    }else{
        Tree origin;
        t=inlineObject(p,l,{},ty,{},&origin);
        expressionOrigins.emplace(name,move(origin));
    }
    p.expect(";");p.ops=ops;
    typed(t,ty);expressions[name]=t;
}
void validateDomain(const string& s,const Tree& t,const Types& vars){
    if(!domains[s].empty())
        require(accepts(sortOf(t,vars),domains[s]),"conclusion outside derive "+domains[s]);
}
void validateImported(const Tree& r,const string& l,const string& s){
    Types vars;
    for(auto& v:r.args[1].args)vars[v.tag]=v.args[0].tag;
    for(auto& a:r.args[2].args)sortOf(a,vars,l,l);
    sortOf(r.args[4],vars,l,l);
    validateDomain(s,r.args[4],vars);
}
Types parameters(const Tree& pars,const string& l,bool allowBool=false){
    Types vars;
    for(auto& v:pars.args){
        auto ty=v.args.at(0).tag;
        require(v.tag!="true"&&v.tag!="false"&&
            ((allowBool&&ty=="Bool")||inLanguage(ty,l)),"invalid parameter "+v.tag);
        vars[v.tag]=ty;
    }
    return vars;
}
// Only system extends edges count. The base already exists at declaration,
// so the single-parent chain is acyclic and preserves language and rules.
bool inheritsFrom(const string& target,const string& source){
    for(auto current=&target;*current!=source;){
        auto it=parent.find(*current);
        if(it==parent.end())return false;
        tick();
        current=&it->second;
    }
    return true;
}
void requireProofSource(const string& target,const string& source){
    require(inheritsFrom(target,source),"proof must belong to this system or an ancestor");
}
string conditionName(string s,const string& name){
    if(syntaxOp(name)){
        require(name!="Syntax.subst","where requires a boolean syntax operation");
        return name;
    }
    for(;;){
        auto id="#"+s+"."+name;
        if(declarations.count(id))return id;
        if(!parent.count(s))break;
        s=parent.at(s);
    }
    throw runtime_error("undeclared condition "+name);
}
void validateCall(const Tree& call,const Types& vars){
    if(syntaxOp(call.tag)){
        require(call.args.size()==syntaxArity(call.tag),"condition arity "+call.tag);
        for(auto& arg:call.args)require(sorts.count(sortOf(arg,vars)),"expected object syntax");
        return;
    }
    auto& pars=declarations.at(call.tag).args[1].args;
    require(pars.size()==call.args.size(),"condition arity "+call.tag);
    for(size_t i=0;i<pars.size();++i)
        require(accepts(sortOf(call.args[i],vars),pars[i].args[0].tag),"condition argument "+call.tag);
}
void condition(Parser& p,const string& s,const string& l,Tree& def){
    auto name=p.name(),id="#"+s+"."+name;
    require(name.find('.')==string::npos&&name!="eq"&&!declarations.count(id),"duplicate or invalid condition "+name);
    auto pars=p.params();parameters(pars,l);
    declarations[id]=Tree("Function",{Tree(id),pars,Tree("Bool")});
    conditionLanguages[id]=l;
    def.args.push_back(Tree("Condition",{Tree(id),pars}));
    p.displayAlias();
    if(!p.take(";"))implement(p,s+"."+name);
}
// Private calls are lexically linked to unspellable internal names. No
// translation, proof operation or external helper can enter a condition.
void linkBody(Tree& t,const Types& links,const Types& vars,const string& l){
    Frame frame(depth);tick();
    if(numeral(t))return;
    if(t.args.empty()&&vars.count(t.tag))return;
    if(t.args.empty()&&!links.count(t.tag)&&t.tag[0]!='@'&&t.tag!="true"&&t.tag!="false"){
        t=syntax(move(t),l,vars);
        sortOf(t,{},l,l);
        return;
    }
    if(localOps.count(l)&&owner.count(l+"."+t.tag)&&!links.count(t.tag))
        t.tag=l+"."+t.tag;
    if(links.count(t.tag))t.tag=links.at(t.tag);
    else if(t.tag[0]=='@'){
        sortOf(t,{},l,l);
    }else require(syntaxOp(t.tag)||t.tag=="eq"||t.tag=="true"||t.tag=="false"||
        (owner.count(t.tag)&&owner.at(t.tag)==l),"invalid condition expression "+t.tag);
    for(auto& child:t.args.edit())linkBody(child,links,vars,l);
}
void implement(Parser& p,string name){
    auto id="#"+name;
    require(declarations.count(id)&&!functions.count(id),"unknown or implemented condition "+name);
    auto l=conditionLanguages.at(id);
    p.scope.language=l;
    auto saved=p.ops;
    if(localOps.count(l))p.ops=localOps.at(l);
    p.expect("{");
    Types links{{name.substr(name.rfind('.')+1),id}};
    vector<Tree> bodies;
    while(p.take("private")){
        auto h=p.name(),key=id+"."+h;
        require(h.find('.')==string::npos&&h!="eq"&&links.emplace(h,key).second,"duplicate private helper");
        auto pars=p.params();parameters(pars,l,true);
        p.expect("->");auto ty=p.reference();
        require(ty=="Bool"||inLanguage(ty,l),"invalid helper result");
        Tree f("Function",{Tree(key),pars,Tree(ty)});
        p.expect("{");functionBody(p,f,l);bodies.push_back(move(f));
    }
    bodies.push_back(declarations.at(id));
    functionBody(p,bodies.back(),l);
    for(auto& f:bodies){
        auto& a=f.args.edit();auto vars=parameters(a[1],l,true);
        if(a[3].tag!="Unit"||!a[3].args.empty())linkBody(a[3],links,vars,l);
        for(size_t i=4;i<a.size();++i){
            Types local=vars;
            vector<const Tree*> todo{&a[i].args[0]};
            while(!todo.empty()){
                auto& pat=*todo.back();todo.pop_back();
                if(pat.args.empty()&&pat.tag[0]=='$')local[pat.tag]="Ast";
                for(auto& child:pat.args)todo.push_back(&child);
            }
            linkBody(a[i].args.edit()[1],links,local,l);
        }
        auto key=a[0].tag;functions[key]=move(f);
    }
    p.ops=saved;
    validateRecursion();
}

#include "lines.inc"
