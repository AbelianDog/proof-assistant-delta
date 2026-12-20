// Members of Runtime. Only language-owned syntax is rebased. Rule labels,
// metavariables and names of side-condition functions have separate roles.
Tree changeLanguage(Tree t,const string& from,const string& to){
    Frame frame(depth);tick();
    size_t offset=t.tag[0]=='@'?1:0;
    if(t.tag.compare(offset,from.size()+1,from+".")==0)
        t.tag.replace(offset,from.size(),to);
    for(auto& child:t.args)child=changeLanguage(move(child),from,to);
    return t;
}

Tree importRule(Parser& p,const string& lang,const string& scope){
    auto source=p.name(),label=p.name();
    require(systems.count(source),"unknown source system "+source);
    const auto& sys=systems.at(source);
    auto from=sys.args[1].args[0].tag;
    string ancestor=lang;
    while(ancestor!=from&&languageParent.count(ancestor))
        ancestor=languageParent.at(ancestor);
    require(from!=lang&&ancestor==from,"expected language extension of "+from);
    Tree rule;
    for(auto& item:sys.args)
        if(item.tag=="Rule"&&item.args.size()>=5&&item.args[0].tag==label)rule=item;
    require(!rule.args.empty(),"unknown source rule "+label);
    require(rule.args.size()==5,"import the original rule directly");
    p.expect("as");rule.args[0]=Tree(p.name());
    map<string,string> judgments;
    while(legacy&&p.take("map")){
        auto old=p.name();p.expect("to");auto dest=p.name();
        require(judgments.emplace(old,dest).second,"duplicate judgment mapping");
        require(signature.count(dest)&&owner.at(dest)==scope,"unknown target judgment "+dest);
        bool found=false;
        for(auto& j:sys.args)
            if(j.tag=="Judgment"&&!j.args.empty()&&j.args[0].tag==old)found=true;
        require(found,"unknown source judgment "+old);
        vector<string> expected;
        for(auto& ty:signature.at(old).second)
            expected.push_back(changeLanguage(Tree(ty),from,lang).tag);
        require(signature.at(dest).second==expected,"judgment signature mismatch");
    }
    auto& fields=rule.args;
    map<string,string> vars;
    for(auto& v:fields[1].args){
        v.args[0]=changeLanguage(v.args[0],from,lang);
        vars[v.tag]=v.args[0].tag;
    }
    auto translate=[&](Tree& j){
        if(!legacy){j=changeLanguage(move(j),from,lang);return;}
        require(judgments.count(j.tag),"missing judgment mapping "+j.tag);
        j.tag=judgments.at(j.tag);
        for(auto& a:j.args)a=changeLanguage(move(a),from,lang);
        require(sortOf(j,vars,scope,lang)=="#"+scope,"invalid translated judgment");
    };
    for(auto& j:fields[2].args)translate(j);
    translate(fields[4]);
    bool wide=p.take("reinstantiate");
    if(wide&&!fields[3].args.empty()){
        p.expect("with");
        auto replacements=p.list([&]{return p.name();});
        require(replacements.size()==fields[3].args.size(),"condition count mismatch");
        size_t i=0;
        for(auto& c:fields[3].args){
            c.tag=replacements[i++];
            if(!legacy){
                c.tag=conditionName(scope,c.tag);
                for(auto& arg:c.args)arg=changeLanguage(move(arg),from,lang);
                validateCall(c,vars);
                continue;
            }
            require(functions.count(c.tag),"unknown condition "+c.tag);
            auto& f=functions.at(c.tag).args;
            require(f[2].tag=="Bool"&&f[1].args.size()==c.args.size(),"condition signature");
            for(size_t k=0;k<c.args.size();++k){
                auto& arg=c.args[k];
                arg=changeLanguage(move(arg),from,lang);
                require(accepts(sortOf(arg,vars,scope,lang),f[1].args[k].args[0].tag),"condition argument");
            }
        }
    }
    p.expect(";");
    fields.push_back(Tree(wide?"Reinstantiate":"Preserve",{Tree(from),Tree(lang),Tree(source),Tree(label)}));
    return rule;
}
