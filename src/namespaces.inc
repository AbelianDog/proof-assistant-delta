// Resolve public names separately from the compact tree tags used by older files.
set<string> namespaces,implicitLanguages;
string member(const string& space,const string& id,bool type)const{
    auto full=space+"."+id;
    if(!visible(full))return {};
    if(!type&&(systems.count(full)||langs.count(full)||namespaces.count(full)||
        macros.count(full)||scripts.count(full)||functions.count(full)||endpoints.count(full)))return full;
    if(!langs.count(space))return {};
    auto key=localOps.count(space)?full:id;
    if(sorts.count(key)&&sorts.at(key)==space)return key;
    if(families.count(key)&&sorts.at(families.at(key).result)==space)return key;
    if(!type){
        if(owner.count(key)&&owner.at(key)==space)return key;
        auto ty=category(key);
        if(!ty.empty()&&sorts.at(ty)==space)return key;
    }
    return {};
}
string resolveMember(const Parser::Scope& scope,const string& n,bool type)const{
    auto dot=n.rfind('.');
    if(dot!=string::npos){
        const auto root=n.substr(0,n.find('.'));
        auto prefix=resolveMember(scope,root,false);
        if(prefix!=root&&(langs.count(prefix)||systems.count(prefix)||namespaces.count(prefix)))
            return prefix+n.substr(n.find('.'));
        auto found=member(n.substr(0,dot),n.substr(dot+1),type);
        return found.empty()?n:found;
    }
    if(!type&&(langs.count(n)||systems.count(n)||moduleFiles.count(n)))return n;
    for(auto space:{scope.language,scope.prefix}){
        while(!space.empty()){
            auto found=member(space,n,type);
            if(!found.empty())return found;
            auto at=space.rfind('.');
            if(at==string::npos)break;
            space.resize(at);
        }
    }
    string result;
    auto consider=[&](const string& space){
        auto found=member(space,n,type);
        if(found.empty())return;
        require(result.empty()||result==found,"ambiguous name "+n+"; qualify with a namespace");
        result=found;
    };
    for(auto& space:scope.opened)consider(space);
    // Historically a unique unqualified sort was visible at file level.
    if(type&&result.empty()&&scope.language.empty()&&n!="nat")
        for(auto& lang:implicitLanguages)consider(lang);
    return result.empty()?n:result;
}
void namespaceBlock(Parser& p){
    auto saved=p.scope;
    auto name=p.reference();
    if(name.find('.')==string::npos){
        auto parent=saved.prefix.empty()?p.module:saved.prefix;
        if(!parent.empty()&&!namespaces.count(name)&&!langs.count(name)&&!systems.count(name))
            name=parent+"."+name;
    }
    if(!p.module.empty()&&name.rfind(p.module+".",0)==0)
        p.locals.insert(name.substr(p.module.size()+1,name.find('.',p.module.size()+1)-p.module.size()-1));
    require(name!="Delta"&&name.rfind("Delta.",0)!=0,"reserved namespace");
    require(p.module.empty()? !moduleFiles.count(name.substr(0,name.find('.'))) :
        name.rfind(p.module+".",0)==0,"cannot extend a foreign module");
    require(name.find('.')==string::npos||namespaces.count(name)||langs.count(name)||systems.count(name)
        ||name.substr(0,name.rfind('.'))==p.module||namespaces.count(name.substr(0,name.rfind('.'))),
        "unknown namespace parent");
    namespaces.insert(name);
    p.scope.prefix=name;
    if(langs.count(name))p.scope.language=name;
    if(systems.count(name))p.scope.language=langOf(name);
    p.expect("{");
    Frame nesting(depth);
    while(!p.take("}")){
        require(p.peek()!="<end>","expected }");
        require(p.peek()!="sort"&&p.peek()!="ctor"&&
                (p.pos+1>=p.tokens.size()||(p.tokens[p.pos+1].first!="+"&&p.tokens[p.pos+1].first!=":")),
                "cannot change a closed grammar in a namespace");
        load(p,true);
    }
    p.scope=move(saved);
}
void openNamespace(Parser& p){
    auto name=p.reference();
    require(namespaces.count(name)||langs.count(name)||systems.count(name)||moduleFiles.count(name),
            "unknown namespace "+name);
    p.scope.opened.insert(name);
    p.expect(";");
}
