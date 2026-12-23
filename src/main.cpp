#include "core.hpp"

struct Runtime {
    bool legacy=false,sigils=true,brief=false;
    map<string,Tree> langs,systems,functions,values,endpoints;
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
    #include "templates.inc"
    // Freeze object names before substituting rule parameters.
    Tree resolve(Tree t,const map<string,string>& vars,bool pure=false){
        Frame guard(depth);
        if(sigils&&t.tag[0]=='$'){
            require(vars.count(t.tag),"unknown abbreviation parameter "+t.tag);
            return t;
        }
        if(pure)require(t.tag[0]!='$'&&!functions.count(t.tag),"program or splice in abbreviation");
        if(t.tag[0]=='$'){
            auto n=t.tag.substr(1);
            require(values.count(n),"unknown splice "+n);
            auto result=values.at(n);
            sortOf(result);
            return result;
        }
        if(t.args.empty()&&!vars.count(t.tag)&&!category(t.tag).empty())t.tag="@"+t.tag;
        for(auto& a:t.args)a=resolve(move(a),vars,pure);
        if(!t.args.empty()&&macros.count(t.tag))return expand(t.tag,t.args,vars,pure);
        return t;
    }
    size_t fuel=100000;
    int depth=0;
    void tick(){if(!fuel)throw Limit{};--fuel;}
    // eval dispatches by tag. A declared syntax node must never become a call.
    void checkFunctionConflict(const string& name, bool conflict) const {
        require(!conflict,"function conflicts with constructor or judgment "+name);
    }
    void add(string h,string type,vector<string> args,string scope){
        checkFunctionConflict(h,functions.count(h));
        require(category(h).empty()&&!macros.count(h)&&!signature.count(h)&&isupper((unsigned char)h[0]),"duplicate or invalid constructor "+h);
        signature[h]={type,args};owner[h]=scope;
    }
    bool numeral(const Tree& t)const{
        return sigils&&t.args.empty()&&!t.tag.empty()&&isdigit((unsigned char)t.tag[0]);
    }
    bool inLanguage(const string& type,const string& lang)const{
        return (sigils&&type=="nat")||(sorts.count(type)&&sorts.at(type)==lang);
    }
    string sortOf(const Tree&t,const map<string,string>&vars={},string scope="",string lang=""){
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
        require(params.size()==t.args.size(),"arity "+t.tag);
        for(size_t i=0;i<params.size();++i){
            auto actual=sortOf(t.args[i],vars,scope,lang);
            require(accepts(actual,params[i]),"sort mismatch in "+t.tag+" argument "+
                    to_string(i+1)+": expected "+params[i]+", got "+actual);
        }
        return type;
    }
    void typed(const Tree&t,string type){
        if(type=="Ast")return;
        if(type=="Code"){require(t.tag=="Code"&&t.args.size()==2,"expected Code");return;}
        if(type=="Proof"){require(t.tag=="Step","expected Step");return;}
        auto actual=sortOf(t);
        require(accepts(actual,type),"expected "+type+", got "+actual);
    }
    map<string,map<string,Parser::Op>> localOps;
    map<string,vector<pair<string,int>>> grammar;
    map<string,string> languageParent;
    // A class constrains later declarations. Only names and series confer membership.
    map<string,set<string>> openNames;
    using NameTest=bool (*)(const string&);
    static bool small(char c){return c>='a'&&c<='z';}
    static bool big(char c){return c>='A'&&c<='Z';}
    const map<string,NameTest> nameTests={
        {"SmallLetter",[](const string& n){return n.size()==1&&small(n[0]);}},
        {"BigLetter",[](const string& n){return n.size()==1&&big(n[0]);}},
        {"SmallWord",[](const string& n){return all_of(n.begin(),n.end(),small);}},
        {"BigWord",[](const string& n){return all_of(n.begin(),n.end(),big);}},
        {"Capitalized",[](const string& n){return n.size()>1&&big(n[0])&&all_of(n.begin()+1,n.end(),small);}},
        {"Any",[](const string& n){return small(n[0])||big(n[0]);}}
    };
    bool allowsName(const string& sort,const string& id)const{
        for(auto& key:openNames.at(sort)){
            if(key.empty()){if(small(id[0]))return true;continue;}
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
    void language(Parser&p){
        string l=p.name();require(!systems.count(l)&&!langs.count(l),"duplicate language");
        bool extending=p.take("extends");
        bool scoped=extending||p.take("scoped");
        if(extending){
            auto base=p.name();
            require(grammar.count(base),"expected scoped base language "+base);
            languageParent[l]=base;
        }
        if(scoped){
            require(isupper((unsigned char)l[0])&&l.find('.')==string::npos,"invalid scoped language "+l);
            p.ops.clear();
        }
        auto qualify=[&](string n){
            if(!scoped)return n;
            require(n.find('.')==string::npos,"expected local name "+n);
            return l+"."+n;
        };
        auto localName=[&]{return qualify(p.name());};
        auto argumentSort=[&]{return sigils&&p.take("nat")?string("nat"):localName();};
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
            require((!sigils||s!=qualify("nat"))&&!families.count(s)&&s!="Ast"&&s!="Code"&&s!="Proof"&&s!="Bool"&&
                    sorts.emplace(s,l).second,"duplicate or reserved sort "+s);
            def.args.emplace_back("Sort",vector<Tree>{Tree(s)});
        };
        auto ctor=[&](string h,string s,vector<string> a){
            if(scoped)require(isupper((unsigned char)h[l.size()+1]),"invalid constructor "+h);
            require(sorts.count(s)&&sorts.at(s)==l,"unknown result sort "+s);
            Tree c("Ctor",{Tree(h),Tree(s)});
            for(auto&v:a){require(inLanguage(v,l),"unknown sort "+v);c.args.emplace_back(v);}
            add(h,s,a,l);def.args.push_back(c);
        };
        while(!p.take("}")){
            if(sigils&&p.take("symbol")){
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
                    p.expect(":");p.expect(":");p.expect("=");declare(s);
                }
                do{
                    string h=p.quoted()?"":p.name();
                    if(p.quoted()){
                        vector<string> a;
                        string symbol;
                        auto op=p.production(h,a,symbol);
                        for(auto& v:a)if(!sigils||v!="nat")v=qualify(v);
                        op.ctor=qualify(op.ctor);
                        p.ops[symbol]=op;
                        require(category(scoped?l+"."+symbol:symbol).empty(),"operator shadows identifier");
                        if(op.kind=="binder"){
                            require(a[1]==s,"binder must bind its result category");
                            binders.insert(op.ctor);
                        }
                        ctor(op.ctor,s,a);
                        if(!scoped)ops=p.ops;
                    }else if(sigils&&h=="nat"){
                        require(!accepts("nat",s),"duplicate nat inclusion");
                        supers["nat"].insert(s);
                        def.args.emplace_back("Includes",vector<Tree>{Tree(s),Tree("nat")});
                    }else if(sigils&&h=="identifier"&&p.peek()!="("){
                        require(openNames[s].insert("").second,"duplicate open identifier "+s);
                        def.args.emplace_back("OpenIdentifier",vector<Tree>{Tree(s)});
                    }else if(sigils&&h=="ident"&&p.take(":")){
                        p.expect(":");auto key=p.name();
                        require(nameTests.count(key),"unknown identifier class ident::"+key);
                        if(p.take("[")){p.expect("nat");p.expect("]");key+="[nat]";}
                        require(openNames[s].insert(key).second,"duplicate identifier class "+key);
                        def.args.emplace_back("IdentifierClass",vector<Tree>{Tree(s),Tree(key)});
                    }else if(h=="identifier"||h=="indexed"||
                             (sigils&&small(h[0])&&p.peek()!="("&&!sorts.count(qualify(h)))){
                        auto entries=(h=="identifier"||h=="indexed")?
                            p.list([&]{return p.name();}):vector<string>{h};
                        require(!entries.empty(),"empty identifier class");
                        for(auto& n:entries){
                            bool seq=h=="indexed";
                            require((small(n[0])||(sigils&&!seq&&big(n[0])))&&n.find('.')==string::npos&&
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
                        if(p.peek()=="(")a=p.list(argumentSort);
                        ctor(qualify(h),s,a);
                    }
                }while(p.take("|"));
            }
            p.expect(";");
        }
        // A binder introduces one identifier, never a compound term.
        for(auto& b:binders)if(owner.at(b)==l){
            const auto& ty=signature.at(b).second[0];
            bool inhabited=false;
            for(auto& v:names)inhabited|=accepts(v.second,ty);
            for(auto& v:series)inhabited|=accepts(v.second,ty);
            for(auto& v:openNames)inhabited|=accepts(v.first,ty);
            require(inhabited&&(!sigils||!accepts("nat",ty)),"binder needs an identifier category");
            for(auto& c:signature)require(!accepts(c.second.first,ty),"compound binder category");
            for(auto& f:families)require(!accepts(f.second.result,ty),"compound binder category");
        }
        if(scoped){
            grammar[l].assign(p.tokens.begin()+start,p.tokens.begin()+p.pos-1);
            localOps[l]=move(p.ops);
            p.ops=ops;
        }
        langs[l]=def;
    }
    void symbolDef(Parser& p){
        vector<string> ids;
        do{ids.push_back(p.name());}while(p.take(","));
        p.expect(":");auto kind=p.name();
        bool variable=openNames.count(kind);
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
                require(allowsName(kind,id),"identifier "+id+" does not match "+kind);
                require(category(name).empty()&&!functions.count(name)&&!signature.count(name)&&!macros.count(name),
                        "invalid or overlapping identifier "+name);
                // Extensions replay a snapshot, including names declared before extends.
                if(scoped){
                    for(auto& token:vector<string>{kind.substr(lang.size()+1),"+","=","identifier","(",id,")",";"})
                        grammar.at(lang).emplace_back(token,0);
                }
                names[name]=kind;
                langs.at(lang).args.emplace_back("Identifier",vector<Tree>{Tree(kind),Tree(name)});
            }else{
                require(isupper((unsigned char)id[0]),"expected uppercase constructor "+id);
                if(arity>fuel)throw Limit{};
                fuel-=arity;
                vector<string> args(arity,family.input);
                add(name,family.result,args,lang);
                Tree ctor("Ctor",{Tree(name),Tree(family.result)});
                for(auto& type:args)ctor.args.emplace_back(type);
                langs.at(lang).args.push_back(move(ctor));
            }
        }
        // Later quotations include the same signature that checks later proofs.
        for(auto& sys:systems)if(sys.second.args[1].args[0].tag==lang)
            sys.second.args[1]=langs.at(lang);
    }
    map<string,string> sorts;
    #include "proofs.inc"
    void systemDef(Parser&p){
        string s=p.name(),base,l;
        require(!sigils||s!="Delta.Syntax","reserved syntax endpoint");
        if(p.take("extends")){
            base=p.name();
            require(systems.count(base),"unknown base "+base);
            l=systems.at(base).args[1].args[0].tag;
        }else{
            p.expect("using");l=p.name();
        }
        require(langs.count(l)&&!systems.count(s)&&!langs.count(s),"invalid system "+s);
        if(localOps.count(l))p.ops=localOps.at(l);
        Tree def("System",{Tree(s),langs.at(l)});set<string> rules;
        string scope=s;
        if(!base.empty()){
            def=systems.at(base);
            def.args[0]=Tree(s);
            for(auto& item:def.args){
                if(item.tag=="Rule"&&!item.args.empty())rules.insert(item.args[0].tag);
                if(item.tag=="Judgment"&&!item.args.empty())scope=owner.at(item.args[0].tag);
            }
        }
        p.expect("{");
        if(!legacy){
            if(!base.empty()){
                parent[s]=base;
                domains[s]=domains[base];
            }
            if(p.take("derive")){
                require(base.empty(),"cannot change inherited derive");
                auto ty=p.name();p.expect(";");
                require(inLanguage(ty,l),"unknown derive sort "+ty);
                domains[s]=ty;
                def.args.push_back(Tree("Derive",{Tree(ty)}));
            }
        }
        while(!p.take("}")){
            if(!legacy&&p.take("condition")){condition(p,s,l,def);continue;}
            if(p.take("judgment")){
                require(legacy,"judgment removed: use object expressions");
                require(base.empty(),"extensions inherit judgments");
                string h=p.name();auto a=p.list([&]{return p.name();});p.expect(";");
                Tree j("Judgment",{Tree(h)});
                for(auto&v:a){require(sorts.count(v)&&sorts.at(v)==l,"unknown judgment sort "+v);j.args.emplace_back(v);}
                add(h,"#"+s,a,s);def.args.push_back(j);continue;
            }
            if(p.take("import")){
                auto rule=importRule(p,l,scope);
                if(!legacy)validateImported(rule,l,s);
                require(rules.insert(rule.args[0].tag).second,"duplicate rule "+rule.args[0].tag);
                def.args.push_back(move(rule));
                continue;
            }
            bool ax=!legacy&&p.take("axiom");
            if(!ax)p.expect("rule");
            string h=p.name();require(rules.insert(h).second,"duplicate rule "+h);
            auto pars=ax&&p.peek()!="("?Tree("Params"):p.params();
            auto vars=parameters(pars,l);
            Tree pre("Premises"),cond("Conditions");p.expect(ax?":":"{");
            if(!legacy){
                if(!ax){
                    while(p.take("premise")){pre.args.push_back(object(p,l,vars));p.expect(";");}
                    while(p.take("where")){
                        auto name=conditionName(s,p.name());
                        Tree call(name,p.list([&]{return object(p,l,vars);}));
                        validateCall(call,vars);cond.args.push_back(call);p.expect(";");
                    }
                    p.expect("conclude");
                }
                auto end=object(p,l,vars);p.expect(";");
                validateDomain(s,end,vars);
                if(!ax)p.expect("}");
                def.args.emplace_back("Rule",vector<Tree>{Tree(h),pars,pre,cond,end});
                continue;
            }
            auto judgment=[&]{
                Tree t=resolve(p.expr(),vars);p.expect(";");
                require(sortOf(t,vars,scope,l)=="#"+scope,"expected judgment in "+h);return t;
            };
            while(p.take("premise"))pre.args.push_back(judgment());
            while(p.take("where")){
                Tree t=resolve(p.expr(),vars);p.expect(";");
                require(functions.count(t.tag),"unknown condition "+t.tag);
                auto&f=functions.at(t.tag);
                require(f.args[2].tag=="Bool"&&f.args[1].args.size()==t.args.size(),"condition signature");
                for(size_t i=0;i<t.args.size();++i)
                    require(accepts(sortOf(t.args[i],vars,scope,l),f.args[1].args[i].args[0].tag),"condition argument");
                cond.args.push_back(t);
            }
            p.expect("conclude");auto end=judgment();p.expect("}");
            def.args.emplace_back("Rule",vector<Tree>{Tree(h),pars,pre,cond,end});
        }
        p.ops=ops;
        systems[s]=def;
        if(legacy&&!base.empty())parent[s]=base;
    }
    Tree check(const string& s,const Tree&t){
        return checkStep(s,t,nullptr);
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
                require(functions.count(c.tag),"missing condition implementation "+c.tag);
                require(eval(c,restricted?original:env)==Tree("true"),"condition rejected "+c.tag);
            }
            return replace_vars(r.args[4],env);
        }
        throw runtime_error("unknown rule "+a[1].tag);
    }
    // Called only on an already checked derivation.
    void retag(Tree& proof,const Tree& dest){
        proof.args[0]=dest;
        for(auto& premise:proof.args[3].args)retag(premise,dest);
    }
    // Snapshots are metalevel values. Never put Code in the object environment.
    map<string,pair<Tree,Tree>> snapshots;
    #include "internalization.inc"
    void snapshotDef(Parser& p){
        auto name=p.metaName();p.expect("=");
        require(!expressions.count(name)&&!exprTemplates.count(name)&&!snapshots.count(name),"duplicate snapshot "+name);
        auto query=p.expr();p.expect(";");
        require(query.tag=="system_code"||query.tag=="reify"||query.tag=="program"||query.tag=="entry","expected system_code or reify or program or entry");
        snapshots.emplace(name,make_pair(query,observe(query)));
    }
    void verifySnapshot(Parser& p){
        auto name=p.metaName();
        if(p.take("=")){internalize(p,name,true);return;}
        p.expect(";");
        require(snapshots.count(name),"unknown snapshot "+name);
        auto& entry=snapshots.at(name);
        auto current=entry.first.tag=="entry"?selectEntry(entry.first,true):observe(entry.first);
        require(current==entry.second,"stale snapshot "+name);
        cout<<"CURRENT "<<name<<" = "<<entry.first<<"\n";
    }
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
        if(links.count(t.tag)&&(!t.args.empty()||category(t.tag).empty()))t.tag=links.at(t.tag);
        for(auto& child:t.args)linkMapExpr(child,links);
    }
    void mapBody(Parser& p,Tree& def){
        Types links{{"lastDigit","#lastDigit"},{"dropDigit","#dropDigit"},
                    {"systemName","#systemName"},{"rulesOf","#rulesOf"},
                    {"ruleNames","#ruleNames"},{"declarationsOf","#declarationsOf"}};
        if(def.args[0].tag[0]!='#'){
            auto group=def.args[0].tag.substr(0,def.args[0].tag.rfind('.'));
            if(endpoints.count(group)&&endpoints.at(group).args[0].tag=="Delta.Syntax")
                for(string view:{"entryOf","definitionOf","parametersOf","resultOf","subjectOf","branchesOf","packageOf"})
                    links.emplace(view,"#syntax."+view);
        }
        vector<Tree> helpers;
        while(p.take("private")){
            auto name=p.name(),id="#map."+def.args[0].tag+"."+name;
            require(islower((unsigned char)name[0])&&name.find('.')==string::npos&&
                    name!="true"&&name!="false"&&name!="eq"&&name!="lastRule"&&name!="reify"&&name!="system_code"&&
                    name!="endpoints"&&name!="split"&&name!="to_ast"&&name!="isBinder"&&
                    name!="check"&&name!="infer"&&name!="lift"&&category(name).empty()&&
                    links.emplace(name,id).second,"invalid or duplicate private map helper "+name);
            auto pars=p.params();
            p.expect("->");auto type=p.name();
            auto valid=[&](const string& ty){return ty=="Bool"||ty=="nat"||ty=="Ast"||sorts.count(ty);};
            require(valid(type),"invalid map helper result");
            for(auto& v:pars.args)require(valid(v.args[0].tag),"invalid map helper parameter");
            helpers.emplace_back("Function",vector<Tree>{Tree(id),pars,Tree(type)});
            p.expect("{");functionBody(p,helpers.back());
        }
        functionBody(p,def);
        // Link calls in executable positions only. Patterns are object syntax.
        auto link=[&](Tree& f){
            linkMapExpr(f.args[3],links);
            for(size_t i=4;i<f.args.size();++i)linkMapExpr(f.args[i].args[1],links);
        };
        link(def);
        for(auto& f:helpers){
            link(f);
            auto id=f.args[0].tag;
            functions.emplace(id,move(f));
        }
    }
    void function(Parser&p,string prefix=""){
        string n=prefix+p.name();
        require(!syntaxEncodings.count(n),"duplicate encoding "+n);
        require(!plans.count(n)&&!templateFolds.count(n),"duplicate proof map or template fold");
        if(!legacy)require(n.find('.',prefix.size())==string::npos,"expected local map name");
        checkFunctionConflict(n,signature.count(n));
        require(!macros.count(n)&&!functions.count(n)&&n!="infer"&&n!="lift"&&n!="eq"&&n!="check"&&n!="split"&&n!="to_ast"&&n!="isBinder"&&n!="reify"&&n!="system_code"&&n!="endpoints","duplicate function "+n);
        auto pars=p.params();
        require(!pars.args.empty()||category(n).empty(),"ambiguous nullary function "+n);
        p.expect("->");string ty=p.name();p.expect("{");
        Tree def("Function",{Tree(n),pars,Tree(ty)});
        if(sigils)mapBody(p,def);else functionBody(p,def);
        functions[n]=def;
    }
    void patternNames(Tree& t,const string& lang){
        Frame guard(depth);
        if(numeral(t))return;
        if(t.tag=="_"||t.tag=="true"||t.tag=="false"||t.tag[0]=='$'||t.tag[0]=='@')return;
        if(localOps.count(lang)&&t.tag.find('.')==string::npos)t.tag=lang+"."+t.tag;
        if(t.args.empty()&&!category(t.tag).empty())t.tag="@"+t.tag;
        else require(!islower((unsigned char)t.tag[0]),"unknown object in pattern; use $ for variables: "+t.tag);
        for(auto& a:t.args)patternNames(a,lang);
    }
    void functionBody(Parser&p,Tree& def,string lang=""){
        if(p.take("match")){
            def.args.push_back(p.expr());p.expect("{");
            while(!p.take("}")){
                auto pat=p.expr();
                // lastRule returns a rule tag even when an object has the same spelling.
                if(sigils&&def.args[3].tag!="lastRule")patternNames(pat,lang);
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
    Tree eval(const Tree&t,const Env&env,Tree* trace=nullptr){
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
        if(!legacy&&h=="lastRule"){
            require(a.size()==1&&a[0].tag=="Step"&&a[0].args.size()==4,"expected proof record");
            return a[0].args[1];
        }
        if(!a.empty()&&macros.count(h))return expand(h,a,{},false);
        if(h=="split"){
            require(a.size()==1,"split arity");
            return {"Parts",{Tree(a[0].tag),Tree("Children",a[0].args)}};
        }
        if(h=="isBinder"){
            require(a.size()==1,"isBinder arity");
            auto&v=a[0];
            return Tree(v.args.empty()&&islower((unsigned char)v.tag[0])&&v.tag!="true"&&v.tag!="false"?"true":"false");
        }
        if(h=="to_ast"){require(a.size()==1,"to_ast arity");return quoteTree(a[0]);}
        if(h=="eq"){require(a.size()==2,"eq arity");return Tree(a[0]==a[1]?"true":"false");}
        if(h=="infer"){
            require(a.size()==2&&a[0].args.empty(),"infer arity");
            return check(a[0].tag,a[1]);
        }
        if(h=="lift"){
            require(a.size()==3&&a[0].args.empty()&&a[1].args.empty(),"lift arity");
            auto goal=check(a[0].tag,a[2]);
            string ancestor=a[1].tag;
            while(ancestor!=a[0].tag&&parent.count(ancestor))ancestor=parent.at(ancestor);
            require(ancestor==a[0].tag,"not an extension");
            retag(a[2],a[1]);
            require(check(a[1].tag,a[2])==goal,"lift mismatch");
            return move(a[2]);
        }
        if(h=="check"){
            require(a.size()==3&&a[0].args.empty(),"check arity");
            require(check(a[0].tag,a[1])==a[2],"goal mismatch");return Tree("true");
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
                if(!match(f[j].args[0],arg,bindings,sigils))continue;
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
    void load(Parser&p){
        p.ops=ops;
        while(p.peek()!="<end>"){
            if(p.take("language"))language(p);
            else if(sigils&&p.take("representation"))representationDef(p);
            else if(sigils&&p.take("internalize")){
                auto name=p.metaName();p.expect("=");internalize(p,name,false);
            }
            else if(sigils&&p.take("snapshot"))snapshotDef(p);
            else if(sigils&&p.take("verify"))verifySnapshot(p);
            else if(sigils&&p.take("symbol"))symbolDef(p);
            else if(p.take("abbr"))abbreviation(p);
            else if(p.take("system"))systemDef(p);
            else if(!legacy&&p.take("expr"))expressionDef(p);
            else if(!legacy&&p.take("proof"))proofDef(p);
            else if(!legacy&&p.take("implement"))implement(p,p.name());
            else if(!legacy&&p.peek()=="fn")throw runtime_error("top-level fn removed: declare a system condition or translation map");
            else if(legacy&&p.take("fn"))function(p);
            else if(sigils&&p.take("translate"))translateBlock(p);
            else if(p.take("translation")){
                string n=p.name();p.expect(":");string s=p.name();p.expect("->");string d=p.name();
                require((systems.count(s)||s=="DML.Syntax"||(sigils&&s=="Delta.Syntax"))&&systems.count(d),"unknown endpoint");
                require(!endpoints.count(n),"duplicate translation");
                endpoints[n]=Tree("Endpoints",{Tree(s),Tree(d)});
                p.expect("{");
                while(!p.take("}")){
                    if(sigils&&p.take("encoding")){
                        require(s=="Delta.Syntax","encoding requires Delta.Syntax");
                        representationDef(p,n,d);
                    }else if(sigils&&p.take("identity"))route(p,n,s,d,true);
                    else if(sigils&&p.take("compose"))route(p,n,s,d,false);
                    else if(sigils&&p.take("proofmap"))proofMap(p,n,s,d);
                    else if(sigils&&p.take("fold"))foldMap(p,n,s,d);
                    else{p.expect(legacy?"fn":"map");function(p,n+".");}
                }
            }else if(!legacy){
                require(p.peek()=="print","expected declaration or print (use --legacy for 0.5 files)");
                p.expect("print");
                auto t=p.expr();p.expect(";");
                cout<<observe(t)<<"\n";
            }else{
                bool let=p.take("let"),test=false;string n;
                if(let){n=p.name();p.expect("=");require(!values.count(n),"duplicate let");}
                else if(!(test=p.take("assert")))p.expect("print");
                Tree expr=p.expr();auto result=eval(expr,values);
                if(let)values[n]=result;
                else if(test){require(result==Tree("true"),"assertion failed");cout<<"PASS "<<p.location()<<"\n";}
                else cout<<result<<"\n";
                p.expect(";");
            }
        }
    }
};
int main(int argc,char**argv){
    Runtime r;
    if(argc<2){cerr<<"delta [--legacy|--v06] [--brief] [--fuel=N] file.delta ...\n";return 1;}
    for(int i=1;i<argc;i++){
        string file=argv[i];
        try{
            if(i==1&&(file=="--legacy"||file=="--v06")){r.legacy=file=="--legacy";r.sigils=false;continue;}
            if(file=="--brief"){r.brief=true;continue;}
            if(file.rfind("--fuel=",0)==0){r.fuel=stoull(file.substr(7));continue;}
            if(r.sigils)r.sorts.emplace("nat","");
            Parser p(file);p.sigils=r.sigils;
            try{r.load(p);}catch(const runtime_error&e){throw runtime_error(p.location()+" near "+p.peek()+": "+e.what());}
        }catch(const Limit&){cerr<<"Incomplete: resource limit\n";return 2;}
        catch(const exception&e){cerr<<"Failed: "<<e.what()<<"\n";return 1;}
    }
}
