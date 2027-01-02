#include "core.hpp"
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif

// Streams belong to a single CLI invocation and never to an editor snapshot.
struct WitnessIO {
    string witnessPath;
    ifstream witnessInput;
    ostringstream witnessOutput;
    struct PlanTrace {
        string saved;
        istringstream input;
        ostringstream output;
    } trace;
    WitnessIO()=default;
    WitnessIO(const WitnessIO& other){
        require(other.witnessPath.empty(),"cannot checkpoint witness IO");
    }
};
struct Runtime : WitnessIO {
    bool brief=false;
    map<string,Tree> langs,systems,functions,endpoints;
    map<string,string> parent;
    void deps(const Tree& t, set<string>& names) const {
        if(functions.count(t.tag)&&names.insert(t.tag).second)
            deps(functions.at(t.tag),names);
        for(auto&x:t.args)deps(x,names);
    }
    Tree bundle(const Tree& root) const {
        Tree links("Dependencies");set<string> names;
        deps(root,names);
        for(auto&n:names)if(root.tag!="Function"||root.args[0].tag!=n)
            links.args.push_back(functions.at(n));
        return {"Code",{root,links}};
    }
    map<string,pair<string,vector<string>>> signature;
    map<string,set<size_t>> repeated;
    bool segmented(const string& head)const{
        auto it=repeated.find(head);
        return it!=repeated.end()&&it->second.size()>1;
    }
    #include "segments.inc"
    bool validArity(const string& head,size_t count)const{
        auto width=signature.at(head).second.size();
        return repeated.count(head)?count>=width-repeated.at(head).size():count==width;
    }
    const string& fieldType(const string& head,size_t count,size_t index)const{
        const auto& fields=signature.at(head).second;
        auto star=repeated.find(head);
        if(star!=repeated.end()&&index>=*star->second.begin()){
            auto pos=*star->second.begin();
            require(!segmented(head),"unresolved variable fields "+head);
            require(validArity(head,count),"arity "+head);
            auto end=count-(fields.size()-pos-1);
            index=index<end?pos:pos+1+(index-end);
        }
        return fields.at(index);
    }
    map<string,string> owner;
    map<string,string> names, series;
    map<string,set<string>> supers;
    string category(string n) const {
        if(names.count(n))return names.at(n);
        while(!n.empty()&&isdigit((unsigned char)n.back()))n.pop_back();
        return series.count(n)?series.at(n):"";
    }
    bool accepts(const string& actual,const string& wanted)const{
        if(actual==wanted)return true;
        if(supers.count(actual))for(auto& s:supers.at(actual))
            if(accepts(s,wanted))return true;
        return false;
    }
    map<string,Parser::Op> ops;
    set<string> binders;
    struct Binding {
        set<size_t> names;
        map<size_t,set<size_t>> atScope;
        const set<size_t>& active(size_t i)const{
            static const set<size_t> none;
            auto it=atScope.find(i);
            return it==atScope.end()?none:it->second;
        }
    };
    map<string,Binding> binding;
    Tree binderMetadata(const string& ctor)const{
        auto& b=binding.at(ctor);
        Tree meta("Binder",{Tree(ctor)});
        if(signature.at(ctor).second.size()==2&&b.names.count(0)&&b.active(1).count(0))return meta;
        for(auto i:b.names)meta.args.emplace_back("NameSlot",vector<Tree>{Tree(to_string(i))});
        for(const auto& [i,active]:b.atScope){
            Tree slot("ScopeSlot",{Tree(to_string(i))});
            // Preserve the previous encoding when every name binds this slot.
            if(active!=b.names)for(auto n:active)
                slot.args.emplace_back("NameSlot",vector<Tree>{Tree(to_string(n))});
            meta.args.push_back(move(slot));
        }
        return meta;
    }
    #include "templates.inc"
    // Freeze object names before substituting rule parameters.
    Tree resolveAbbreviation(Tree t,const map<string,string>& vars){
        Frame guard(depth);
        if(t.tag[0]=='$'){
            require(vars.count(t.tag),"unknown abbreviation parameter "+t.tag);
            return t;
        }
        require(!functions.count(t.tag),"program or splice in abbreviation");
        if(t.args.empty()&&!vars.count(t.tag)&&!category(t.tag).empty())t.tag="@"+t.tag;
        auto hints=fieldHints(t);
        for(auto& a:t.args.edit())a=resolveAbbreviation(move(a),vars);
        resolveFields(t,vars,hints);
        if(!t.args.empty()&&macros.count(t.tag))return expand(t.tag,t.args,vars,true);
        return t;
    }
    size_t fuel=100000;
    int depth=0;
    void tick(){if(!fuel)throw Limit{};--fuel;}
    // eval dispatches by tag. A declared syntax node must never become a call.
    void checkFunctionConflict(const string& name, bool conflict) const {
        require(!conflict,"function conflicts with constructor "+name);
    }
    void add(string h,string type,vector<string> args,string scope,bool familyName=false){
        checkFunctionConflict(h,functions.count(h));
        require(category(h).empty()&&!macros.count(h)&&!signature.count(h)&&(familyName||isupper((unsigned char)h[0])),"duplicate or invalid constructor "+h);
        signature[h]={type,args};owner[h]=scope;
    }
    bool numeral(const Tree& t)const{
        return t.args.empty()&&!t.tag.empty()&&isdigit((unsigned char)t.tag[0]);
    }
    bool inLanguage(const string& type,const string& lang)const{
        return type=="nat"||(sorts.count(type)&&sorts.at(type)==lang);
    }
    // Only cache ground sorts during one proof, while the signature is fixed.
    // Holding the tree keeps its child array alive and forces copies on write.
    struct GroundSort { Tree tree; string type; size_t cost; int depth; };
    map<const Tree*,GroundSort> groundSorts;
    bool checkingProof=false;
    string sortOf(const Tree&t,const map<string,string>&vars={},string scope="",string lang=""){
        if(!checkingProof||!vars.empty()||!scope.empty()||!lang.empty()||t.args.empty())
            return inferSort(t,vars,scope,lang);
        const auto key=&t.args.front();
        auto found=groundSorts.find(key);
        if(found!=groundSorts.end()){
            const auto& old=found->second;
            // The outer constructor need not be shared with the child array.
            if(depth<=old.depth && old.tree==t){
                if(fuel<old.cost){fuel=0;throw Limit{};}
                fuel-=old.cost;
                return old.type;
            }
        }
        const size_t before=fuel;
        auto type=inferSort(t,vars,scope,lang);
        if(groundSorts.size()<8192&&before-fuel>=8)
            groundSorts.insert_or_assign(key,GroundSort{t,type,before-fuel,depth});
        return type;
    }
    string inferSort(const Tree&t,const map<string,string>&vars,const string& scope,const string& lang){
        Frame frame(depth);tick();
        if(numeral(t))return "nat";
        if(t.args.empty()&&vars.count(t.tag))return vars.at(t.tag);
        if(t.tag=="true"||t.tag=="false"){require(t.args.empty(),"bad bool");return "Bool";}
        if(t.tag[0]=='@'){
            auto type=category(t.tag.substr(1));
            require(t.args.empty()&&!type.empty(),"undeclared identifier "+t.tag);
            require(lang.empty()||sorts.at(type)==lang,"foreign identifier "+t.tag);
            return type;
        }
        require(signature.count(t.tag),"unknown constructor or parameter "+t.tag);
        if(!scope.empty())require(owner.at(t.tag)==scope||owner.at(t.tag)==lang,"foreign constructor "+t.tag);
        auto& [type,params]=signature.at(t.tag);
        require(!segmented(t.tag),"unresolved variable fields "+t.tag);
        require(validArity(t.tag,t.args.size()),"arity "+t.tag);
        for(size_t i=0;i<t.args.size();++i){
            auto actual=sortOf(t.args[i],vars,scope,lang);
            const auto& expected=fieldType(t.tag,t.args.size(),i);
            if(!accepts(actual,expected))
                throw runtime_error("sort mismatch in "+t.tag+" argument "+
                    to_string(i+1)+": expected "+expected+", got "+actual);
        }
        return type;
    }
    void typed(const Tree&t,string type){
        if(type=="Ast")return;
        if(type=="Code"){require(t.tag=="Code"&&t.args.size()==2,"expected Code");return;}
        if(type=="Proof"){require(t.tag=="Step","expected Step");return;}
        auto actual=sortOf(t);
        if(!accepts(actual,type))throw runtime_error("expected "+type+", got "+actual);
    }
    map<string,map<string,Parser::Op>> localOps;
    map<string,vector<pair<string,int>>> grammar;
    map<string,string> languageParent;
    // Open classes constrain both explicit and inferred declarations.
    map<string,set<string>> openNames;
    using NameTest=bool (*)(const string&);
    static bool small(char c){return c>='a'&&c<='z';}
    static bool big(char c){return c>='A'&&c<='Z';}
    static bool greekName(const string& n){
        static const set<string> letters={
            "alpha","beta","gamma","delta","epsilon","zeta","eta","theta",
            "iota","kappa","lambda","mu","nu","xi","omicron","pi",
            "rho","sigma","tau","upsilon","phi","chi","psi","omega"
        };
        string key=n;
        if(!key.empty()&&big(key[0]))key[0]+='a'-'A';
        return letters.count(key);
    }
    const map<string,NameTest> nameTests={
        {"Greek",greekName},
        {"SmallLetter",[](const string& n){return n.size()==1&&small(n[0]);}},
        {"BigLetter",[](const string& n){return n.size()==1&&big(n[0]);}},
        {"SmallWord",[](const string& n){return all_of(n.begin(),n.end(),small);}},
        {"BigWord",[](const string& n){return all_of(n.begin(),n.end(),big);}},
        {"Capitalized",[](const string& n){return n.size()>1&&big(n[0])&&all_of(n.begin()+1,n.end(),small);}},
        {"Any",[](const string& n){return small(n[0])||big(n[0]);}}
    };
    const map<string,string> lexicalClasses={
        {"lower","SmallLetter"},{"upper","BigLetter"},{"lowerword","SmallWord"},
        {"upperword","BigWord"},{"capital","Capitalized"},{"greek","Greek"},{"any","Any"}
    };
    bool lexicalMatch(const string& key,const string& id)const{
        auto split=key.find("_#"),sep=id.find('_');
        auto letters=[&](const string& kind,const string& text){
            return !text.empty()&&all_of(text.begin(),text.end(),[](char c){return small(c)||big(c);})
                &&nameTests.at(lexicalClasses.at(kind))(text);
        };
        if(!letters(key.substr(1,split==string::npos?split:split-1),id.substr(0,sep)))return false;
        if(sep==string::npos)return true;
        if(split==string::npos||sep+1==id.size())return false;
        auto sub=key.substr(split+2),value=id.substr(sep+1);
        if(sub=="num")return value.find_first_not_of("0123456789")==string::npos;
        return letters(sub,value);
    }
    bool allowsName(const string& sort,const string& id,bool implicit=false)const{
        for(auto& key:openNames.at(sort)){
            if(key.empty()){if(!implicit&&small(id[0]))return true;continue;}
            if(key[0]=='#'){if(lexicalMatch(key,id))return true;continue;}
            auto base=id;
            auto suffix=key.find('[');
            if(suffix!=string::npos){
                while(!base.empty()&&isdigit((unsigned char)base.back()))base.pop_back();
            }
            if(!base.empty()&&nameTests.at(key.substr(0,suffix))(base))return true;
        }
        return false;
    }
    struct Family {string input,result;};
    map<string,Family> families;
    #include "imports.inc"
    // Presentation metadata stays outside the quoted language.
    map<string,vector<string>> preferredNames;
    map<string,map<string,Tree>> layouts;
    map<string,string> inlineDisplays;
    map<string,size_t> grammarEnd;
    #include "grammar.inc"
    void displayBlock(Parser& p){
        auto lang=p.reference();
        require(langs.count(lang),"unknown display language "+lang);
        set<string> seen;
        p.expect("{");
        while(!p.take("}")){
            auto name=p.name();
            if(name.find('.')==string::npos){
                auto local=member(lang,name,false);
                if(!local.empty())name=local;
            }else name=resolveMember(p.scope,p.checked(name),false);
            p.checked(name);
            auto macro=macros.find(name);
            bool abbreviation=macro!=macros.end()&&inLanguage(macro->second.result,lang);
            require(abbreviation||(signature.count(name)&&owner.at(name)==lang),"unknown display target "+name);
            require(seen.insert(name).second,"duplicate display target "+name);
            Tree layout("Display",{Tree(name)});
            if(p.peek()=="("){
                require(!repeated.count(name),"display parameters require fixed arity");
                set<string> args;
                auto list=p.list([&]{auto id=p.metaName();require(args.insert(id).second,"duplicate display parameter");return id;});
                for(auto& id:list)layout.args.emplace_back(id);
                auto arity=abbreviation?macro->second.params.args.size():signature.at(name).second.size();
                require(list.size()==arity,"display arity mismatch "+name);
            }
            p.expect(":");p.expect("=");p.displayText();
            layout.args.emplace_back(p.tokens[p.pos-1].first);
            layouts[lang][name]=move(layout);
            p.expect(";");
        }
    }
    void language(Parser&p){
        string l=p.declaration();require(!systems.count(l)&&!langs.count(l),"duplicate language");
        bool extending=p.take("extends");
        bool scoped=extending||p.take("scoped")||!p.module.empty()||!p.scope.prefix.empty();
        if(!scoped)implicitLanguages.insert(l);
        // Keep old compact tags when free. A second grammar may reuse any of them.
        for(size_t i=p.pos;!scoped&&i<p.tokens.size()&&p.tokens[i].first!="}";++i){
            const auto& t=p.tokens[i].first;
            if(t=="nat"||t=="<end>")continue;
            scoped=sorts.count(t)||signature.count(t)||!category(t).empty()||families.count(t)||
                (t=="#"&&!openNames.empty())||
                (t.size()>2&&t.front()=='"'&&ops.count(t.substr(1,t.size()-2)));
        }
        if(extending){
            auto base=p.reference();
            require(grammar.count(base),"expected scoped base language "+base);
            languageParent[l]=base;
        }
        if(scoped){
            require(isupper((unsigned char)l[0]),"invalid scoped language "+l);
            p.ops.clear();
        }
        auto qualify=[&](string n){
            if(!scoped)return n;
            require(n.find('.')==string::npos,"expected local name "+n);
            return l+"."+n;
        };
        auto localName=[&]{return qualify(p.name());};
        auto argumentSort=[&]{return p.take("nat")?string("nat"):localName();};
        Tree def("Language",{Tree(l)});p.expect("{");
        // Replay only checked productions under the new prefix, using the same
        // inclusion, identifier, notation and binder checks as a fresh grammar.
        auto start=p.pos;
        if(extending){
            const auto& inherited=grammar.at(languageParent.at(l));
            auto line=p.tokens.at(start-1).second;
            p.tokens.insert(p.tokens.begin()+start,inherited.begin(),inherited.end());
            for(size_t i=0;i<inherited.size();++i)p.tokens[start+i].second=line;
            def.args.emplace_back("Extends",vector<Tree>{Tree(languageParent.at(l))});
        }
        auto declare=[&](string s){
            if(scoped){
                auto local=s.substr(l.size()+1);
                require(local!="Ast"&&local!="Code"&&local!="Proof"&&local!="Bool","reserved sort "+local);
            }
            require(s!=qualify("nat")&&!families.count(s)&&s!="Ast"&&s!="Code"&&s!="Proof"&&s!="Bool"&&
                    sorts.emplace(s,l).second,"duplicate or reserved sort "+s);
            def.args.emplace_back("Sort",vector<Tree>{Tree(s)});
        };
        auto ctor=[&](string h,string s,vector<string> a){
            if(scoped)require(isupper((unsigned char)h[l.size()+1]),"invalid constructor "+h);
            require(sorts.count(s)&&sorts.at(s)==l,"unknown result sort "+s);
            Tree c("Ctor",{Tree(h),Tree(s)});
            for(auto&v:a){require(inLanguage(v,l),"unknown sort "+v);c.args.emplace_back(v);}
            if(repeated.count(h))for(auto pos:repeated.at(h)){
                auto& field=c.args.edit()[2+pos];
                field=Tree("Repeat",{field});
            }
            add(h,s,a,l);def.args.push_back(c);
        };
        auto declareBinding=[&](const string& head,const map<string,size_t>& slots){
            if(!slots.empty()){
                p.expect("binds");
                auto positions=[&]{
                    set<size_t> result;
                    do{
                        auto id=p.metaName();
                        require(slots.count(id)&&result.insert(slots.at(id)).second,"invalid binding parameter "+id);
                    }while(p.take(","));
                    return result;
                };
                Binding spec;
                do{
                    auto names=positions();p.expect("in");auto scopes=positions();
                    spec.names.insert(names.begin(),names.end());
                    for(auto scope:scopes)for(auto name:names){
                        tick();
                        require(spec.atScope[scope].insert(name).second,"duplicate binding edge");
                    }
                }while(p.take("binds"));
                for(auto i:spec.names)require(!spec.atScope.count(i),"binding name cannot be its own scope");
                binders.insert(head);
                binding[head]=move(spec);
            }
        };
        set<string> representatives;
        while(!p.take("}")){
            if(p.take("symbol")){
                auto family=localName();
                string input;
                if(p.take("(")){
                    input=argumentSort();p.expect("*");p.expect(")");
                    require(inLanguage(input,l),"unknown symbol input "+input);
                }
                p.expect(":");auto result=localName();
                require(sorts.count(result)&&sorts.at(result)==l,"unknown symbol result "+result);
                require(!sorts.count(family)&&families.emplace(family,Family{input,result}).second,
                        "duplicate symbol family "+family);
                Tree declaration("Family",{Tree(family),Tree(result)});
                if(!input.empty())declaration.args.emplace_back(input);
                def.args.push_back(move(declaration));
            }
            else if(p.take("sort"))declare(localName());
            else if(p.take("ctor")){
                string h=localName();auto a=p.list(argumentSort);
                p.expect(":");ctor(h,localName(),a);
            }else{
                string s=localName();
                if(p.take("+")){
                    p.expect("=");require(sorts.count(s)&&sorts.at(s)==l,"unknown sort "+s);
                }else{
                    // Display names are not constructors or object identifiers.
                    if(p.peek()!=":"){
                        do{
                            auto name=p.metaName();
                            preferredNames[s].push_back(name.substr(1));
                            require(representatives.insert(name).second,
                                    "invalid or duplicate representative "+name);
                        }while(p.take(","));
                    }
                    p.expect(":");p.expect(":");p.expect("=");declare(s);
                }
                do{
                    if(p.take("#")){
                        auto base=p.name();
                        bool indexed=base.back()=='_';
                        if(indexed)base.pop_back();
                        require(lexicalClasses.count(base),"unknown identifier class #"+base);
                        string key="#"+base;
                        if(indexed){
                            p.expect("#");auto sub=p.name();
                            require(sub=="num"||lexicalClasses.count(sub),"invalid subscript class #"+sub);
                            key+="_#"+sub;
                        }
                        require(openNames[s].insert(key).second,"duplicate identifier class "+key);
                        def.args.emplace_back("IdentifierClass",vector<Tree>{Tree(s),Tree(key)});
                        continue;
                    }
                    string h=p.quoted()?"":p.name();
                    if(p.quoted()){
                        vector<string> a;
                        string symbol;
                        map<string,size_t> slots;
                        p.lastDisplay.clear();
                        auto op=p.production(h,a,symbol,slots);
                        for(auto& v:a)if(v!="nat")v=qualify(v);
                        op.ctor=qualify(op.ctor);
                        p.ops[symbol]=op;
                        if(!p.lastDisplay.empty())inlineDisplays[op.ctor]=p.lastDisplay;
                        require(category(scoped?l+"."+symbol:symbol).empty(),"operator shadows identifier");
                        if(op.kind=="binder"){
                            require(a[1]==s,"binder must bind its result category");
                            binders.insert(op.ctor);
                            binding[op.ctor]={{0},{{1,{0}}}};
                        }
                        ctor(op.ctor,s,a);
                        declareBinding(op.ctor,slots);
                        if(!scoped)ops=p.ops;
                    }else if(h=="nat"){
                        require(!accepts("nat",s),"duplicate nat inclusion");
                        supers["nat"].insert(s);
                        def.args.emplace_back("Includes",vector<Tree>{Tree(s),Tree("nat")});
                    }else if(h=="identifier"&&p.peek()!="("){
                        require(openNames[s].insert("").second,"duplicate open identifier "+s);
                        def.args.emplace_back("OpenIdentifier",vector<Tree>{Tree(s)});
                    }else if(h=="ident"&&p.take(":")){
                        p.expect(":");auto key=p.name();
                        require(nameTests.count(key),"unknown identifier class ident::"+key);
                        if(p.take("[")){p.expect("nat");p.expect("]");key+="[nat]";}
                        require(openNames[s].insert(key).second,"duplicate identifier class "+key);
                        def.args.emplace_back("IdentifierClass",vector<Tree>{Tree(s),Tree(key)});
                    }else if(h=="identifier"||h=="indexed"||
                             (small(h[0])&&p.peek()!="("&&!sorts.count(qualify(h)))){
                        auto entries=(h=="identifier"||h=="indexed")?
                            p.list([&]{return p.name();}):vector<string>{h};
                        require(!entries.empty(),"empty identifier class");
                        for(auto& n:entries){
                            bool seq=h=="indexed";
                            require((small(n[0])||(!seq&&big(n[0])))&&n.find('.')==string::npos&&
                                n!="true"&&n!="false"&&(!seq||!isdigit((unsigned char)n.back())),
                                "invalid identifier "+n);
                            n=qualify(n);
                            require(category(n).empty()&&!signature.count(n)&&!macros.count(n),"overlapping identifier "+n);
                            for(auto& item:p.ops){
                                string r=scoped?l+"."+item.first:item.first;
                                if(seq)while(!r.empty()&&isdigit((unsigned char)r.back()))r.pop_back();
                                require(r!=n,"identifier shadows operator");
                            }
                            for(auto& f:functions){
                                string r=f.first;
                                if(seq)while(!r.empty()&&isdigit((unsigned char)r.back()))r.pop_back();
                                require(r!=n||!f.second.args[1].args.empty(),"ambiguous nullary function "+f.first);
                            }
                            if(seq){
                                for(auto& e:names){
                                    string r=e.first;
                                    while(isdigit((unsigned char)r.back()))r.pop_back();
                                    require(r!=n,"overlapping identifier "+n);
                                }
                            }
                            (seq?series:names)[n]=s;
                            def.args.push_back(Tree(seq?"Indexed":"Identifier",{Tree(s),Tree(n)}));
                        }
                    }else if(sorts.count(qualify(h))&&p.peek()!="("){
                        h=qualify(h);
                        require(sorts.at(h)==l&&!accepts(s,h)&&!accepts(h,s),"invalid inclusion "+h);
                        supers[h].insert(s);
                        def.args.push_back(Tree("Includes",{Tree(s),Tree(h)}));
                    }else{
                        vector<string> a;
                        if(p.peek()=="("&&openNames.count(qualify(h))){
                            auto family=qualify(h);
                            p.expect("(");auto input=argumentSort();p.expect("*");p.expect(")");
                            require(inLanguage(input,l),"unknown symbol input "+input);
                            require(families.emplace(family,Family{input,s}).second,"duplicate symbol family "+family);
                            def.args.emplace_back("Family",vector<Tree>{Tree(family),Tree(s),Tree(input)});
                            continue;
                        }
                        map<string,size_t> slots;
                        if(p.take("(")&&!p.take(")")){
                            do{
                                if(p.take("(")){
                                    auto id=p.metaName();
                                    require(slots.emplace(id,a.size()).second,"duplicate binding parameter "+id);
                                    p.expect(":");a.push_back(argumentSort());p.expect(")");
                                    continue;
                                }
                                auto ty=argumentSort();
                                size_t count=1;
                                if(p.take("*")){
                                    if(p.peek()==","||p.peek()==")"){
                                        repeated[qualify(h)].insert(a.size());
                                        a.push_back(ty);
                                        continue;
                                    }
                                    require(isdigit((unsigned char)p.peek()[0]),"expected fixed repetition count");
                                    try{count=stoull(p.peek());}catch(const out_of_range&){throw Limit{};}
                                    ++p.pos;
                                    if(count>fuel)throw Limit{};
                                    fuel-=count;
                                }
                                a.insert(a.end(),count,ty);
                            }while(p.take(","));
                            p.expect(")");
                        }
                        require(slots.empty()||!repeated.count(qualify(h)),"binding requires fixed positions");
                        ctor(qualify(h),s,a);
                        p.displayAlias();
                        if(!p.lastDisplay.empty())inlineDisplays[qualify(h)]=p.lastDisplay;
                        declareBinding(qualify(h),slots);
                    }
                }while(p.take("|"));
            }
            p.expect(";");
        }
        // A binder introduces one identifier, never a compound term.
        for(auto& b:binders)if(owner.at(b)==l)for(auto i:binding.at(b).names){
            const auto& ty=signature.at(b).second[i];
            bool inhabited=false;
            for(auto& v:names)inhabited|=accepts(v.second,ty);
            for(auto& v:series)inhabited|=accepts(v.second,ty);
            for(auto& v:openNames)inhabited|=accepts(v.first,ty);
            require(inhabited&&(!accepts("nat",ty)),"binder needs an identifier category");
            for(auto& c:signature)require(!accepts(c.second.first,ty),"compound binder category");
            for(auto& f:families)require(!accepts(f.second.result,ty),"compound binder category");
        }
        grammar[l].assign(p.tokens.begin()+start,p.tokens.begin()+p.pos-1);
        if(scoped){
            localOps[l]=move(p.ops);
            p.ops=ops;
        }
        grammarEnd[l]=def.args.size();
        langs[l]=def;
    }
    void registerName(const string& lang,const string& kind,const string& id){
        bool scoped=localOps.count(lang);
        auto name=scoped?lang+"."+id:id;
        require(allowsName(kind,id),"identifier "+id+" does not match "+kind);
        require(category(name).empty()&&!functions.count(name)&&!signature.count(name)&&!macros.count(name),
                "invalid or overlapping identifier "+name);
        // Extensions replay declarations, including names declared before extends.
        {
            for(auto& token:vector<string>{scoped?kind.substr(lang.size()+1):kind,"+","=","identifier","(",id,")",";"})
                grammar.at(lang).emplace_back(token,0);
        }
        names[name]=kind;
        langs.at(lang).args.emplace_back("Identifier",vector<Tree>{Tree(kind),Tree(name)});
    }
    // Only object syntax can introduce a name. Never guess from a program tag.
    bool implicitName(const string& lang,const string& id){
        if(id.empty()||id.find('.')!=string::npos||id=="true"||id=="false"||
           (!small(id[0])&&!big(id[0]))||macros.count(id)||functions.count(id))return false;
        auto name=localOps.count(lang)?lang+"."+id:id;
        auto& notation=localOps.count(lang)?localOps.at(lang):ops;
        if(signature.count(name)||macros.count(name)||notation.count(id))return false;
        string kind;
        for(auto& entry:openNames){
            if(families.count(entry.first)||sorts.at(entry.first)!=lang||!allowsName(entry.first,id,true))continue;
            require(kind.empty(),"ambiguous identifier "+id+"; declare symbol with a sort");
            kind=entry.first;
        }
        if(kind.empty())return false;
        registerName(lang,kind,id);
        refreshLanguage(lang);
        return true;
    }
    void symbolDef(Parser& p){
        vector<string> ids;
        do{ids.push_back(p.name());}while(p.take(","));
        p.expect(":");auto kind=p.reference(true);
        bool variable=openNames.count(kind)&&!families.count(kind);
        require(variable||families.count(kind),"unknown or closed symbol class "+kind);
        auto family=variable?Family{"",kind}:families.at(kind);
        auto lang=sorts.at(family.result);
        bool scoped=localOps.count(lang);
        auto& notation=scoped?localOps.at(lang):ops;
        size_t arity=0;
        if(!family.input.empty()){
            p.expect("(");
            require(isdigit((unsigned char)p.peek()[0]),"expected symbol arity");
            try{arity=stoull(p.peek());}catch(const out_of_range&){throw Limit{};}
            ++p.pos;p.expect(")");
        }
        p.expect(";");
        for(auto& id:ids){
            require(id.find('.')==string::npos&&!notation.count(id)&&id!="true"&&id!="false",
                    "invalid symbol "+id);
            auto name=scoped?lang+"."+id:id;
            if(variable){
                registerName(lang,kind,id);
            }else{
                bool lexical=openNames.count(kind);
                if(lexical)require(allowsName(kind,id),"identifier "+id+" does not match "+kind);
                else require(isupper((unsigned char)id[0]),"expected uppercase constructor "+id);
                if(arity>fuel)throw Limit{};
                fuel-=arity;
                vector<string> args(arity,family.input);
                add(name,family.result,args,lang,lexical);
                Tree ctor("Ctor",{Tree(name),Tree(family.result)});
                for(auto& type:args)ctor.args.emplace_back(type);
                langs.at(lang).args.push_back(move(ctor));
            }
        }
        refreshLanguage(lang);
    }
    void refreshLanguage(const string& lang){
        // Later quotations include the same signature that checks later proofs.
        for(auto& sys:systems)if(sys.second.args[1].args[0].tag==lang)
            sys.second.args.edit()[1]=langs.at(lang);
    }
    map<string,string> sorts;
    #include "proofs.inc"
    #include "syntax.inc"
    void systemDef(Parser&p){
        string s=p.declaration(),base,l;
        if(p.take("extends")){
            base=p.reference();
            require(systems.count(base),"unknown base "+base);
            l=systems.at(base).args[1].args[0].tag;
        }else{
            p.expect("using");l=p.reference();
        }
        require(langs.count(l)&&!systems.count(s)&&!langs.count(s),"invalid system "+s);
        p.scope.language=l;
        if(localOps.count(l))p.ops=localOps.at(l);
        Tree def("System",{Tree(s),langs.at(l)});set<string> rules;
        if(!base.empty()){
            def=systems.at(base);
            def.args.edit()[0]=Tree(s);
            for(auto& item:def.args){
                if(item.tag=="Rule"&&!item.args.empty())rules.insert(item.args[0].tag);
            }
        }
        p.expect("{");
        if(!base.empty()){
            parent[s]=base;
            domains[s]=domains[base];
            if(numerals.count(base))numerals.emplace(s,numerals.at(base));
        }
        if(p.take("abbr"))numeralDef(p,s,l);
        if(p.take("derive")){
            require(base.empty(),"cannot change inherited derive");
            auto ty=p.reference(true);p.expect(";");
            require(inLanguage(ty,l),"unknown derive sort "+ty);
            domains[s]=ty;
            def.args.push_back(Tree("Derive",{Tree(ty)}));
        }

        while(!p.take("}")){
            if(p.take("abbr")){numeralDef(p,s,l);continue;}
            if(p.take("condition")){condition(p,s,l,def);continue;}
            if(p.take("import")){
                auto rule=importRule(p,l,s);
                validateImported(rule,l,s);
                require(rules.insert(rule.args[0].tag).second,"duplicate rule "+rule.args[0].tag);
                def.args.push_back(move(rule));
                continue;
            }
            bool ax=p.take("axiom");
            if(!ax)p.expect("rule");
            string h=p.name();require(rules.insert(h).second,"duplicate rule "+h);
            auto pars=ax&&p.peek()!="("?Tree("Params"):p.params();
            auto vars=parameters(pars,l);
            Tree pre("Premises"),cond("Conditions");p.expect(ax?":":"{");
            if(!ax){
                while(p.take("premise")){pre.args.push_back(object(p,l,vars,s));p.expect(";");}
                while(p.take("where")){
                    auto name=conditionName(s,p.name());
                    if(syntaxOp(name)){
                        Tree call(name,p.list([&]{return object(p,l,vars,s);}));
                        validateCall(call,vars);
                        cond.args.push_back(move(call));
                        p.expect(";");
                        continue;
                    }
                    const auto& params=declarations.at(name).args[1].args;
                    size_t index=0;
                    Tree call(name,p.list([&]{
                        require(index<params.size(),"condition arity "+name);
                        return object(p,l,vars,s,params[index++].args[0].tag);
                    }));
                    validateCall(call,vars);cond.args.push_back(call);p.expect(";");
                }
                p.expect("conclude");
            }
            auto end=object(p,l,vars,s,domains[s],ax?nullptr:&pars,&cond);p.expect(";");
            validateDomain(s,end,vars);
            if(!ax)p.expect("}");
            def.args.emplace_back("Rule",vector<Tree>{Tree(h),pars,pre,cond,end});
        }
        p.ops=ops;
        def.args.edit()[1]=langs.at(l);
        systems[s]=def;
    }
    // Only completed recursive checks in the current concrete proof qualify.
    // Pin the COW children so a new record cannot reuse their address.
    struct CheckedStep { Tree record,goal; size_t cost; int depth; };
    map<const Tree*,CheckedStep> checkedSteps;
    Tree check(const string& s,const Tree&t){
        if(!checkingProof||t.tag!="Step"||t.args.size()!=4||t.args[0].tag!=s)
            return checkStep(s,t,nullptr);
        auto key=&t.args.front();
        auto it=checkedSteps.find(key);
        if(it!=checkedSteps.end()&&depth<=it->second.depth){
            const auto& entry=it->second;
            if(fuel<entry.cost){fuel=0;throw Limit{};}
            fuel-=entry.cost;
            return entry.goal;
        }
        auto before=fuel;
        auto goal=checkStep(s,t,nullptr);
        if(checkedSteps.size()<8192)
            checkedSteps.insert_or_assign(key,CheckedStep{t,goal,before-fuel,depth});
        return goal;
    }
    // Replay may reuse conclusions of earlier checked lines in this system.
    // External records and the final proof always take the recursive path.
    Tree checkStep(const string& s,const Tree&t,const vector<const Tree*>* known){
        Frame frame(depth);tick();
        require(systems.count(s)&&t.tag=="Step"&&t.args.size()==4,"expected Step in "+s);
        const auto&a=t.args;
        require(a[0]==Tree(s)&&a[2].tag=="Args"&&a[3].tag=="From","bad system or proof fields");
        for(auto&r:systems.at(s).args){
            if(r.tag!="Rule"||r.args.size()<5||!(r.args[0]==a[1]))continue;
            auto&pars=r.args[1].args;auto&pre=r.args[2].args;
            require(pars.size()==a[2].args.size()&&pre.size()==a[3].args.size(),"rule arity "+a[1].tag);
            Env env;
            for(size_t i=0;i<pars.size();++i){
                typed(a[2].args[i],pars[i].args[0].tag);env[pars[i].tag]=a[2].args[i];
            }
            Env original;
            bool restricted=r.args.size()==6&&r.args[5].tag=="Preserve";
            if(restricted){
                const auto& info=r.args[5].args;
                const auto& from=info[0].tag;
                const auto& to=info[1].tag;
                for(auto& v:pars){
                    auto old=changeLanguage(env.at(v.tag),to,from);
                    auto wanted=changeLanguage(v.args[0],to,from);
                    require(accepts(sortOf(old,{},from,from),wanted.tag),"outside original sort "+wanted.tag);
                    original.emplace(v.tag,move(old));
                }
            }
            if(known)require(known->size()==pre.size(),"checked premise count");
            for(size_t i=0;i<pre.size();++i){
                auto expected=replace_vars(pre[i],env);
                require(known?*known->at(i)==expected:check(s,a[3].args[i])==expected,
                        "premise mismatch "+a[1].tag);
            }
            for(auto&c:r.args[3].args){
                require(syntaxOp(c.tag)||functions.count(c.tag),"missing condition implementation "+c.tag);
                const auto& bindings=restricted?original:env;
                // Built-in guards consume instantiated object trees, not executable terms.
                auto result=syntaxOp(c.tag)?syntaxOperation(c.tag,replace_vars(c,bindings).args):eval(c,bindings);
                if(!(result==Tree("true")))
                    throw ConditionRejected("condition rejected "+c.tag);
            }
            return replace_vars(r.args[4],env);
        }
        throw runtime_error("unknown rule "+a[1].tag);
    }
    // Called only on an already checked derivation.
    void retag(Tree& proof,const Tree& dest){
        proof.args.edit()[0]=dest;
        for(auto& premise:proof.args.edit()[3].args.edit())retag(premise,dest);
    }
    #include "internalization.inc"
    Tree inspectSystem(const string& op,const vector<Tree>& a){
        require(a.size()==1&&a[0].tag=="Code"&&a[0].args.size()==2&&
                a[0].args[0].tag=="System"&&a[0].args[0].args.size()>=2,
                op+" expects system_code");
        const auto& items=a[0].args[0].args;
        if(op=="systemName")return items[0];
        bool grammarView=op=="declarationsOf";
        require(items[1].tag=="Language"&&!items[1].args.empty(),"invalid reflected language");
        const auto& entries=grammarView?items[1].args:items;
        Tree result("End");
        int length=0;
        for(size_t i=entries.size();i>(grammarView?1u:2u);){
            tick();
            const auto& item=entries[--i];
            if(!grammarView){
                if(item.tag!="Rule")continue;
                require(item.args.size()==5,"invalid reflected rule");
            }
            if(++length>256)throw Limit{};
            vector<Tree> pair;
            pair.push_back(op=="ruleNames"?item.args[0]:item);
            pair.push_back(move(result));
            result=Tree("More",move(pair));
        }
        return result;
    }
    void linkMapExpr(Tree& t,const Types& links){
        Frame guard(depth);
        if(t.tag.find('.')!=string::npos){
            auto dot=t.tag.rfind('.');
            auto tag=member(t.tag.substr(0,dot),t.tag.substr(dot+1),false);
            if(!tag.empty())t.tag=tag;
        }
        if(links.count(t.tag)&&(!t.args.empty()||category(t.tag).empty()))t.tag=links.at(t.tag);
        for(auto& child:t.args.edit())linkMapExpr(child,links);
    }
    void mapBody(Parser& p,Tree& def){
        Types links{{"lastDigit","#lastDigit"},{"dropDigit","#dropDigit"},
                    {"systemName","#systemName"},{"rulesOf","#rulesOf"},
                    {"ruleNames","#ruleNames"},{"declarationsOf","#declarationsOf"}};
        if(def.args[0].tag[0]!='#'){
            auto group=def.args[0].tag.substr(0,def.args[0].tag.rfind('.'));
            if(endpoints.count(group)&&endpoints.at(group).args[0].tag=="Delta.Syntax")
                for(string view:{"entryOf","parametersOf","resultOf","subjectOf","branchesOf","packageOf"})
                    links.emplace(view,"#syntax."+view);
        }
        vector<Tree> helpers;
        while(p.take("private")){
            auto name=p.name(),id="#map."+def.args[0].tag+"."+name;
            require(islower((unsigned char)name[0])&&name.find('.')==string::npos&&
                    name!="true"&&name!="false"&&name!="eq"&&name!="lastRule"&&name!="reify"&&name!="system_code"&&
                    name!="endpoints"&&name!="split"&&
                    name!="infer"&&category(name).empty()&&
                    links.emplace(name,id).second,"invalid or duplicate private map helper "+name);
            auto pars=p.params();
            p.expect("->");auto type=p.reference();
            auto valid=[&](const string& ty){return ty=="Bool"||ty=="nat"||ty=="Ast"||sorts.count(ty);};
            require(valid(type),"invalid map helper result");
            for(auto& v:pars.args)require(valid(v.args[0].tag),"invalid map helper parameter");
            helpers.emplace_back("Function",vector<Tree>{Tree(id),pars,Tree(type)});
            p.expect("{");functionBody(p,helpers.back());
        }
        functionBody(p,def);
        // Link calls in executable positions only. Patterns are object syntax.
        auto link=[&](Tree& f){
            linkMapExpr(f.args.edit()[3],links);
            for(size_t i=4;i<f.args.size();++i)linkMapExpr(f.args.edit()[i].args.edit()[1],links);
        };
        link(def);
        for(auto& f:helpers){
            link(f);
            auto id=f.args[0].tag;
            functions.emplace(id,move(f));
        }
    }
    void function(Parser&p,const string& prefix,const string& source,const string& target){
        string n=prefix+p.name();
        require(!syntaxOp(n)&&!syntaxQuote(n),"reserved syntax operation "+n);
        require(!syntaxEncodings.count(n),"duplicate encoding "+n);
        require(!plans.count(n)&&!templateFolds.count(n),"duplicate proof map or template fold");
        require(n.find('.',prefix.size())==string::npos,"expected local map name");
        checkFunctionConflict(n,signature.count(n));
        require(!macros.count(n)&&!functions.count(n)&&n!="infer"&&n!="eq"&&n!="split"&&n!="reify"&&n!="system_code"&&n!="endpoints","duplicate function "+n);
        auto pars=p.params();
        require(!pars.args.empty()||category(n).empty(),"ambiguous nullary function "+n);
        if(p.take("(")){
            require(systems.count(source)&&pars.args.size()==1&&
                    inLanguage(pars.args[0].args[0].tag,langOf(source)),
                    "output parameters require one source expression");
            auto lang=langOf(target);
            Tree slots("Params");
            set<string> seen;
            do{
                auto id=p.reference();
                if(localOps.count(lang)&&id.find('.')==string::npos)id=lang+"."+id;
                auto type=category(id);
                require(!type.empty()&&inLanguage(type,lang),"expected target identifier "+id);
                require(seen.insert(id).second,"duplicate output parameter "+id);
                slots.args.emplace_back("@"+id,vector<Tree>{Tree(type)});
            }while(p.take(","));
            p.expect(")");
            outputSlots.emplace(n,move(slots));
        }
        p.expect("->");string ty=p.reference();p.expect("{");
        require(!outputSlots.count(n)||inLanguage(ty,langOf(target)),"expected target expression");
        Tree def("Function",{Tree(n),pars,Tree(ty)});
        mapBody(p,def);
        if(numerals.count(target)&&inLanguage(ty,langOf(target))&&ty!="nat"){
            for(size_t i=4;i<def.args.size();++i){
                auto& rhs=def.args.edit()[i].args.edit()[1];
                expandNumbers(rhs,target,ty);
                p.checkHeight(rhs);
            }
        }
        functions[n]=def;
    }
    void patternNames(Tree& t,const string& lang){
        Frame guard(depth);
        if(numeral(t))return;
        if(lang.empty()&&t.tag.find('.')!=string::npos){
            auto dot=t.tag.rfind('.');
            auto tag=member(t.tag.substr(0,dot),t.tag.substr(dot+1),false);
            if(!tag.empty())t.tag=tag;
        }
        if(t.tag=="_"||t.tag=="true"||t.tag=="false"||t.tag[0]=='$'||t.tag[0]=='@')return;
        if(localOps.count(lang)&&t.tag.find('.')==string::npos)t.tag=lang+"."+t.tag;
        if(t.args.empty()&&!category(t.tag).empty())t.tag="@"+t.tag;
        else require(!islower((unsigned char)t.tag[0]),"unknown object in pattern; use $ for variables: "+t.tag);
        for(auto& a:t.args.edit())patternNames(a,lang);
    }
    void functionBody(Parser&p,Tree& def,string lang=""){
        if(p.take("match")){
            def.args.push_back(p.expr());p.expect("{");
            while(!p.take("}")){
                auto pat=p.expr();
                // lastRule returns a rule tag even when an object has the same spelling.
                if(def.args[3].tag!="lastRule")patternNames(pat,lang);
                p.expect("=>");auto rhs=p.expr();
                def.args.emplace_back("Case",vector<Tree>{pat,rhs});
                if(!p.take(",")){p.expect("}");break;}
            }
        }else{
            def.args.emplace_back("Unit");
            def.args.emplace_back("Case",vector<Tree>{Tree("_"),p.expr()});
        }
        p.expect("}");
    }
    #include "recursion.inc"
    Tree eval(const Tree&t,const Env&env,Tree* trace=nullptr){
        validateRecursion();
        Frame frame(depth);tick();
        if(numeral(t))return t;
        string h=t.tag;
        if(t.args.empty()&&env.count(h))return env.at(h);
        if(h[0]=='@'){
            require(!category(h.substr(1)).empty(),"undeclared identifier "+h);
            return t;
        }
        if(t.args.empty()&&!category(h).empty())return Tree("@"+h);
        if(h=="endpoints"){
            require(t.args.size()==1&&endpoints.count(t.args[0].tag),"unknown translation");
            return endpoints.at(t.args[0].tag);
        }
        if(h=="reify"||h=="system_code"){
            require(t.args.size()==1&&t.args[0].args.empty(),"quote name expected");
            auto&defs=h=="reify"?functions:systems;
            if(h=="reify"&&plans.count(t.args[0].tag))return quotePlan(t.args[0].tag);
            require(defs.count(t.args[0].tag),"unknown definition");
            return bundle(defs.at(t.args[0].tag));
        }
        vector<Tree> a;
        for(auto&v:t.args)a.push_back(eval(v,env,trace));
        if(h.rfind("#syntax.",0)==0)return inspectProgram(h.substr(8),a);
        if(h=="#systemName"||h=="#rulesOf"||h=="#ruleNames"||h=="#declarationsOf")
            return inspectSystem(h.substr(1),a);
        if(h=="#lastDigit"||h=="#dropDigit"){
            require(a.size()==1&&numeral(a[0]),h.substr(1)+" expects one nat");
            const auto& digits=a[0].tag;
            if(h=="#lastDigit")return Tree(digits.substr(digits.size()-1));
            return Tree(digits.size()==1?"0":digits.substr(0,digits.size()-1));
        }
        if(h=="lastRule"){
            require(a.size()==1&&a[0].tag=="Step"&&a[0].args.size()==4,"expected proof record");
            return a[0].args[1];
        }
        if(!a.empty()&&macros.count(h))return expand(h,a,{},false);
        if(h=="split"){
            require(a.size()==1,"split arity");
            return {"Parts",{Tree(a[0].tag),Tree("Children",a[0].args)}};
        }
        if(syntaxOp(h))return syntaxOperation(h,a);
        if(h=="eq"){require(a.size()==2,"eq arity");return Tree(a[0]==a[1]?"true":"false");}
        if(h=="infer"){
            require(a.size()==2&&a[0].args.empty(),"infer arity");
            return check(a[0].tag,a[1]);
        }
        if(functions.count(h)){
            auto&f=functions.at(h).args;Env local;
            require(a.size()==f[1].args.size(),"arity "+h);
            for(size_t i=0;i<a.size();++i){
                auto&v=f[1].args[i];typed(a[i],v.args[0].tag);local[v.tag]=a[i];
            }
            Tree children;
            auto nested=trace?&children:nullptr;
            auto arg=eval(f[3],local,nested);
            for(size_t j=4;j<f.size();++j){
                Env bindings;
                if(!match(f[j].args[0],arg,bindings))continue;
                for(auto&v:bindings)local[v.first]=v.second;
                auto out=eval(f[j].args[1],local,nested);
                typed(out,f[2].tag);
                if(trace)recordCall(*trace,h,move(a),move(arg),j-3,move(children),out);
                return out;
            }
            throw runtime_error("no matching case in "+h);
        }
        require(isupper((unsigned char)h[0])||h=="true"||h=="false","unknown function or variable "+h);
        return {h,move(a)};
    }
    #include "namespaces.inc"
    #include "modules.inc"
    void load(Parser&p,bool single=false){
        if(!single)p.ops=ops;
        while(p.peek()!="<end>"){
            require(p.peek()!="module"&&p.peek()!="import","module and imports must precede declarations");
            p.restricted=p.take("private");
            if(p.restricted){
                require(!p.module.empty(),"private declaration requires module");
                auto kind=p.peek();
                require(kind=="language"||kind=="system"||Parser::proofKeyword(kind)||kind=="translation"||
                        kind=="abbr"||kind=="tactic"||kind=="ruleset"||kind=="representation","invalid private declaration "+kind);
            }
            auto priorLanguage=p.scope.language;
            if(p.take("namespace"))namespaceBlock(p);
            else if(p.take("open"))openNamespace(p);
            else if(p.take("language"))language(p);
            else if(p.take("display"))displayBlock(p);
            else if(p.take("representation"))representationDef(p);
            else if(p.peek()=="internalize"||p.peek()=="verify"){
                bool verify=p.take("verify");
                if(verify&&p.take("tactic")){verifyTactic(p);if(single)return;continue;}
                if(!verify)p.expect("internalize");
                auto name=p.metaName();p.expect("=");internalize(p,name,verify);
            }
            else if(p.take("symbol"))symbolDef(p);
            else if(p.take("abbr"))abbreviation(p);
            else if(p.take("system"))systemDef(p);
            else if(p.take("expr"))expressionDef(p);
            else if(p.take("tactic"))tacticDef(p);
            else if(p.take("ruleset"))ruleSetDef(p);
            else if(p.take("simp"))simpDef(p);
            else if(p.takeProof())proofDef(p);
            else if(p.take("implement")){implement(p,p.reference());validateRecursion();}
            else if(p.take("translate"))translateBlock(p);
            else if(p.take("translation")){
                string n=p.declaration();p.expect(":");string s=p.reference();p.expect("->");string d=p.reference();
                require(systems.count(s)&&systems.count(d),"unknown endpoint");
                require(!endpoints.count(n),"duplicate translation");
                endpoints[n]=Tree("Endpoints",{Tree(s),Tree(d)});
                p.expect("{");
                while(!p.take("}")){
                    if(p.take("encoding")){
                        require(s=="Delta.Syntax","encoding requires Delta.Syntax");
                        representationDef(p,n,d);
                    }else if(p.take("identity"))route(p,n,s,d,true);
                    else if(p.take("compose"))route(p,n,s,d,false);
                    else if(p.take("proofmap"))proofMap(p,n,s,d);
                    else if(p.take("fold"))foldMap(p,n,s,d);
                    else{p.expect("map");function(p,n+".",s,d);}
                }
                validateRecursion();
            }else{
                p.expect("print");
                auto t=p.expr();p.expect(";");
                cout<<observe(t)<<"\n";
            }
            p.scope.language=priorLanguage;
            if(single)return;
        }
    }
};
#include "session.inc"
int main(int argc,char**argv){
    Runtime r;
    r.sorts.emplace("nat","");
    if(argc<2){cerr<<"delta [--brief] [--fuel=N] [--prf=FILE|--save-prf=FILE|--check-prf=FILE] file.delta ...\n";return 1;}
    try{
        if(argc==2&&(string(argv[1])=="--editor"||string(argv[1])=="--session")){
#ifdef _WIN32
            _setmode(_fileno(stdin),_O_BINARY);
            _setmode(_fileno(stdout),_O_BINARY);
#endif
            if(string(argv[1])=="--session")return editorSession(cin);
            r.editorInput(cin);
        }else for(int i=1;i<argc;i++){
            string file=argv[i];
            if(file=="--brief"){r.brief=true;continue;}
            if(file.rfind("--fuel=",0)==0){r.fuel=stoull(file.substr(7));continue;}
            if(file.rfind("--prf=",0)==0||file.rfind("--save-prf=",0)==0||file.rfind("--check-prf=",0)==0){
                r.witnessOption(file);
                continue;
            }
            require(file.rfind("--",0)!=0,"unknown option "+file);
            r.discover(file);
        }
        require(!r.orderedFiles.empty(),"expected an input file");
        r.installSyntax();
        r.loadModules();
        r.finishWitnesses();
    }catch(const OpenGoals& draft){cerr<<draft.message<<"\n";return 2;}
    catch(const Limit&){cerr<<"Incomplete: resource limit\n";return 2;}
    catch(const exception&e){cerr<<"Failed: "<<e.what()<<"\n";return 1;}
}
