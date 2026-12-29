// Members of Runtime. Stored bodies are fully expanded syntax, never programs.
struct Macro { Tree params,body; bool binds; string result; };
map<string,Macro> macros;

void inspectTemplate(const Tree& t,set<string> bound,bool& binds){
    Frame frame(depth);tick();
    if(binders.count(t.tag)){
        binds=true;
        const auto& n=t.args.at(0);
        require(n.tag[0]=='@',"template binder needs a literal object name");
        bound.insert(n.tag);
        inspectTemplate(t.args.at(1),move(bound),binds);
        return;
    }
    if(t.tag[0]=='@'&&!bound.count(t.tag)){
        auto type=category(t.tag.substr(1));
        for(auto& b:binders)
            require(!accepts(type,signature.at(b).second[0]),"free template name "+t.tag);
    }
    for(auto& a:t.args)inspectTemplate(a,bound,binds);
}

void abbreviation(Parser& p){
    auto n=p.declaration(true);
    require(category(n).empty()&&isupper((unsigned char)n[0])&&!macros.count(n)&&!functions.count(n)&&
            !signature.count(n),"invalid abbreviation "+n);
    auto params=p.params();
    require(!params.args.empty(),"abbreviation needs a parameter");
    auto result=p.take(":")?p.reference():string();p.expect("=");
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
    auto body=resolveAbbreviation(p.expr(),vars);
    p.expect(";");
    if(result.empty()){
        result=sortOf(body,vars);
        require(sorts.count(result),"unknown abbreviation sort");
        if(lang.empty())lang=sorts.at(result);
        require(inLanguage(result,lang),"foreign abbreviation result");
    }
    require(accepts(sortOf(body,vars,lang,lang),result),"abbreviation result mismatch");
    bool binds=false;
    inspectTemplate(body,{},binds);
    macros.emplace(n,Macro{move(params),move(body),binds,result});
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
    if(binders.count(t.tag)){
        auto original=t.args[0].tag;
        auto chosen=avoid.count(original)?unused(original,used):original;
        used.insert(chosen);
        renaming[original]=chosen;
        result.args.emplace_back(chosen);
        result.args.push_back(instantiate(t.args[1],args,move(renaming),avoid,used));
    }else for(auto& child:t.args)
        result.args.push_back(instantiate(child,args,renaming,avoid,used));
    return result;
}

Tree expand(const string& n,const vector<Tree>& actual,const map<string,string>& vars,bool pure){
    return fillTemplate(macros.at(n),n,actual,vars,pure);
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
