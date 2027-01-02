// Members of Runtime. Only language-owned syntax is rebased. Rule labels,
// metavariables and names of side-condition functions have separate roles.
Tree changeLanguage(Tree t,const string& from,const string& to){
    Frame frame(depth);tick();
    size_t offset=t.tag[0]=='@'?1:0;
    // Compact legacy tags have no prefix. Only rebase syntax owned by the source.
    if(localOps.count(from)){
        if(t.tag.compare(offset,from.size()+1,from+".")==0)
            t.tag.replace(offset,from.size()+1,localOps.count(to)?to+".":"");
    }else if(localOps.count(to)){
        auto head=t.tag.substr(offset);
        bool owned=offset?inLanguage(category(head),from):
            (owner.count(head)&&owner.at(head)==from)||(sorts.count(head)&&sorts.at(head)==from);
        if(owned)t.tag.insert(offset,to+".");
    }
    for(auto& child:t.args.edit())child=changeLanguage(move(child),from,to);
    return t;
}

Tree importRule(Parser& p,const string& lang,const string& scope){
    auto source=p.reference(),label=p.name();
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
    p.expect("as");rule.args.edit()[0]=Tree(p.name());
    auto& fields=rule.args.edit();
    map<string,string> vars;
    for(auto& v:fields[1].args.edit()){
        v.args.edit()[0]=changeLanguage(v.args[0],from,lang);
        vars[v.tag]=v.args[0].tag;
    }
    for(auto& j:fields[2].args.edit())j=changeLanguage(move(j),from,lang);
    fields[4]=changeLanguage(move(fields[4]),from,lang);
    bool wide=p.take("reinstantiate");
    if(wide&&!fields[3].args.empty()){
        p.expect("with");
        auto replacements=p.list([&]{return p.name();});
        require(replacements.size()==fields[3].args.size(),"condition count mismatch");
        size_t i=0;
        for(auto& c:fields[3].args.edit()){
            c.tag=replacements[i++];
            c.tag=conditionName(scope,c.tag);
            for(auto& arg:c.args.edit())arg=changeLanguage(move(arg),from,lang);
            validateCall(c,vars);
        }
    }
    p.expect(";");
    fields.push_back(Tree(wide?"Reinstantiate":"Preserve",{Tree(from),Tree(lang),Tree(source),Tree(label)}));
    return rule;
}
