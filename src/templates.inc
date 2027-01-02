// Members of Runtime. Stored bodies are fully expanded syntax, never programs.
struct Macro { Tree params,body; bool binds; string result; size_t displayId=0; };
map<string,Macro> macros;
vector<string> displayNames;
// Ordinary macro hints grow upward. Source quotations grow downward and
// keep the previous hint on the checked image for one-layer unfolding.
struct SourceView {string system; Tree source,image; vector<Tree> actual;};
vector<SourceView> sourceViews;
Tree keepSource(string system,Tree source,Tree image,vector<Tree> actual={}){
    sourceViews.push_back({move(system),move(source),image,move(actual)});
    image.abbreviation=size_t(0)-sourceViews.size();
    return image;
}
const SourceView* sourceView(const Tree& t)const{
    auto index=size_t(0)-t.abbreviation;
    if(!index||index>sourceViews.size())return nullptr;
    const auto& view=sourceViews[index-1];
    return view.image==t?&view:nullptr;
}

void inspectTemplate(const Tree& t,set<string> bound,bool& binds,const string& param=""){
    Frame frame(depth);tick();
    if(binders.count(t.tag)){
        auto& slots=binding.at(t.tag);
        for(auto i:slots.names){
            auto& n=t.args[i];
            if(!param.empty()&&n.tag==param)continue;
            binds=true;
            require(n.tag[0]=='@',"template binder needs a literal object name");
        }
        for(size_t i=0;i<t.args.size();++i)if(!slots.names.count(i)){
            auto inner=bound;
            for(auto j:slots.active(i))inner.insert(t.args[j].tag);
            inspectTemplate(t.args[i],move(inner),binds,param);
        }
        return;
    }
    if(t.tag[0]=='@'&&!bound.count(t.tag)){
        auto type=category(t.tag.substr(1));
        for(auto& b:binders)for(auto i:binding.at(b).names)
            require(!accepts(type,signature.at(b).second[i]),"free template name "+t.tag);
    }
    for(auto& a:t.args)inspectTemplate(a,bound,binds,param);
}

void abbreviation(Parser& p){
    auto n=p.declaration(true);
    require(category(n).empty()&&isupper((unsigned char)n[0])&&!macros.count(n)&&!functions.count(n)&&
            !signature.count(n),"invalid abbreviation "+n);
    auto params=p.params();
    require(!params.args.empty(),"abbreviation needs a parameter");
    auto result=p.take(":")?p.reference(true):string();p.expect("=");
    require(result.empty()||sorts.count(result),"unknown abbreviation sort");
    string lang=result.empty()?string():sorts.at(result);
    map<string,string> vars;
    for(auto& v:params.args){
        auto ty=v.args[0].tag;
        if(result.empty()&&lang.empty()&&ty!="nat"&&sorts.count(ty))lang=sorts.at(ty);
        require(v.tag!="true"&&v.tag!="false"&&
            inLanguage(ty,lang),"bad abbreviation parameter");
        vars[v.tag]=ty;
    }
    if(localOps.count(lang))p.ops=localOps.at(lang);
    auto raw=p.expr();
    auto qualifyBody=[&](auto& self,Tree& t)->void{
        if(t.tag.rfind(lang+".",0)==0&&!localOps.count(lang)&&!macros.count(t.tag))
            t.tag=t.tag.substr(lang.size()+1);
        if(t.tag.find('.')==string::npos&&t.tag[0]!='$'){
            auto id=member(lang,t.tag,false);
            if(!id.empty())t.tag=id;
        }
        for(auto& a:t.args.edit())self(self,a);
    };
    qualifyBody(qualifyBody,raw);
    p.ops=ops;
    auto body=resolveAbbreviation(move(raw),vars);
    if(result.empty()){
        result=sortOf(body,vars);
        require(sorts.count(result),"unknown abbreviation sort");
        if(lang.empty())lang=sorts.at(result);
        require(inLanguage(result,lang),"foreign abbreviation result");
    }
    require(accepts(sortOf(body,vars,lang,lang),result),"abbreviation result mismatch");
    bool binds=false;
    string param;
    if(p.take("as")){
        require(!p.restricted&&p.quoted(),"expected public quoted abbreviation operator");
        auto q=p.peek();++p.pos;
        auto symbol=q.substr(1,q.size()-2),kind=Parser::fixity(p.name());
        bool scoped=localOps.count(lang);
        if(scoped)p.ops=localOps.at(lang);
        require(!symbol.empty()&&!p.ops.count(symbol),"duplicate or empty operator "+symbol);
        require(Parser::unicodeMark(symbol)||Parser::operatorWord(symbol)||symbol=="->"||
                (symbol.size()==1&&string("=+-*/^!~&<>%").find(symbol)!=string::npos),"unsupported operator "+symbol);
        require(category(scoped?lang+"."+symbol:symbol).empty(),"operator shadows identifier");
        for(auto& item:p.ops)for(auto& sep:item.second.after)
            require(symbol!=sep,"operator conflicts with separator "+symbol);
        require(kind=="prefix"||kind=="postfix"||kind=="binder"||kind=="left"||kind=="right"||kind=="non","invalid operator form");
        require(params.args.size()==(kind=="prefix"||kind=="postfix"?1u:2u),"abbreviation operator arity");
        if(kind=="binder"){
            param=params.args[0].tag;
            require(params.args[1].args[0].tag==result,"binder must bind its result category");
            std::function<bool(const Tree&)> uses=[&](const Tree& t){
                if(binders.count(t.tag))for(auto i:binding.at(t.tag).names)if(t.args[i].tag==param)return true;
                for(auto& a:t.args)if(uses(a))return true;
                return false;
            };
            require(uses(body),"missing parameter binder");
        }
        p.notation(n,symbol,kind);
        if(scoped){localOps[lang]=move(p.ops);p.ops=ops;}
        else ops=p.ops;
    }
    p.expect(";");
    inspectTemplate(body,{},binds,param);
    displayNames.push_back(n);
    macros.emplace(n,Macro{move(params),move(body),binds,result,displayNames.size()});
}

void collect(const Tree& t,set<string>& out,const map<string,string>& vars,bool& symbolic){
    Frame frame(depth);tick();
    if(t.tag[0]=='@')out.insert(t.tag);
    if(t.args.empty()&&vars.count(t.tag))symbolic=true;
    for(auto& a:t.args)collect(a,out,vars,symbolic);
}

string unused(const string& old,const set<string>& used){
    auto ty=category(old.substr(1));
    for(auto& entry:series)if(entry.second==ty){
        for(size_t i=0;;++i){
            tick();
            auto id="@"+entry.first+to_string(i);
            if(!used.count(id))return id;
        }
    }
    for(auto& entry:names)if(entry.second==ty&&!used.count("@"+entry.first))return "@"+entry.first;
    throw runtime_error("no fresh identifier in "+ty);
}

Tree instantiate(const Tree& t,const Env& args,map<string,string> renaming,
                 const set<string>& avoid,set<string>& used){
    Frame frame(depth);tick();
    if(t.args.empty()){
        // A binder shadows an output name even when no renaming was needed.
        if(renaming.count(t.tag))return Tree(renaming.at(t.tag));
        if(args.count(t.tag))return args.at(t.tag);
        return t;
    }
    Tree result(t.tag);
    result.abbreviation=t.abbreviation;
    if(binders.count(t.tag)){
        auto& slots=binding.at(t.tag);
        result.args.edit().resize(t.args.size());
        for(auto i:slots.names){
            auto original=t.args[i].tag;
            if(original.front()=='$'&&args.count(original)){
                result.args.edit()[i]=args.at(original);
                continue;
            }
            auto chosen=avoid.count(original)?unused(original,used):original;
            used.insert(chosen);
            result.args.edit()[i]=Tree(chosen);
        }
        for(size_t i=0;i<t.args.size();++i)if(!slots.names.count(i)){
            auto inner=renaming;
            for(auto j:slots.active(i))if(t.args[j].tag.front()!='$')
                inner[t.args[j].tag]=result.args[j].tag;
            result.args.edit()[i]=instantiate(t.args[i],args,move(inner),avoid,used);
        }
    }else for(auto& child:t.args)
        result.args.push_back(instantiate(child,args,renaming,avoid,used));
    return result;
}

Tree expand(const string& n,const vector<Tree>& actual,const map<string,string>& vars,bool pure){
    auto& m=macros.at(n);
    auto result=fillTemplate(m,n,actual,vars,pure);
    // A projection has no constructor on which to retain its spelling.
    if(m.body.args.empty())return keepSource(n,Tree(),move(result),actual);
    result.abbreviation=m.displayId;
    return result;
}
Tree fillTemplate(const Macro& m,const string& n,const vector<Tree>& actual,const map<string,string>& vars,bool pure){
    string label=n[0]=='$'?"expression template":"abbreviation";
    require(actual.size()==m.params.args.size(),label+" arity "+n);
    Env args;
    set<string> avoid;
    bool symbolic=false;
    for(size_t i=0;i<actual.size();++i){
        const auto& param=m.params.args[i];
        require(accepts(sortOf(actual[i],vars),param.args[0].tag),label+" argument "+n);
        args[param.tag]=actual[i];
        collect(actual[i],avoid,vars,symbolic);
    }
    // Nested templates will be freshened again at their final use.
    require(pure||!symbolic||!m.binds,"binder abbreviation requires concrete rule arguments");
    auto used=avoid;
    collect(m.body,used,{},symbolic);
    return instantiate(m.body,args,{},avoid,used);
}
