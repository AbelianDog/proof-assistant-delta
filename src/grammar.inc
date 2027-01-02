// Session-only export of checked declarations. No editor input is trusted.
static void writeGrammarJSON(ostream& out,const Tree& t){
    out<<"[\"";
    for(unsigned char ch:t.tag){
        if(ch=='"'||ch=='\\')out<<'\\'<<ch;
        else if(ch<32)out<<"\\u00"<<"0123456789abcdef"[ch/16]<<"0123456789abcdef"[ch%16];
        else out<<ch;
    }
    out<<'"';
    for(auto& arg:t.args){out<<',';writeGrammarJSON(out,arg);}
    out<<']';
}
string grammarJSON()const{
    ostringstream out;
    out<<'[';
    bool comma=false;
    for(auto& [lang,def]:langs){
        if(!visible(lang)||!grammarEnd.count(lang))continue;
        if(comma)out<<',';
        comma=true;
        Tree model(lang);
        for(size_t i=1;i<grammarEnd.at(lang);++i){
            auto& item=def.args[i];
            model.args.push_back(item);
            if(item.tag=="Sort"){
                auto& sort=item.args[0].tag;
                if(preferredNames.count(sort)){
                    Tree reps("Names",{Tree(sort)});
                    for(auto& n:preferredNames.at(sort))reps.args.emplace_back(n);
                    model.args.push_back(move(reps));
                }
            }
            if(item.tag!="Ctor")continue;
            auto& name=item.args[0].tag;
            if(inlineDisplays.count(name))model.args.emplace_back("Alias",vector<Tree>{Tree(name),Tree(inlineDisplays.at(name))});
            if(binding.count(name))for(auto& [scope,slots]:binding.at(name).atScope)
                for(auto slot:slots)model.args.emplace_back("Binds",vector<Tree>{Tree(name),Tree(to_string(slot)),Tree(to_string(scope))});
        }
        auto& table=localOps.count(lang)?localOps.at(lang):ops;
        for(auto& [symbol,op]:table){
            if(!owner.count(op.ctor)||owner.at(op.ctor)!=lang)continue;
            Tree notation("Operator",{Tree(op.ctor),Tree(symbol),Tree(op.kind),Tree(to_string(op.power))});
            for(auto& sep:op.after)notation.args.emplace_back(sep);
            model.args.push_back(move(notation));
        }
        if(layouts.count(lang))for(auto& pair:layouts.at(lang))model.args.push_back(pair.second);
        writeGrammarJSON(out,model);
    }
    out<<']';
    return out.str();
}
