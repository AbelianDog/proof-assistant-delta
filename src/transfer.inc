// Change the interpretation of an occurrence, never an equal-looking
// subtree of its expansion. Only follow calls into this proof's system.
Tree changeInterpretation(const Tree& t,const string& meta,const string& via,size_t& changed){
    Frame guard(depth);tick();
    if(t.args.empty()&&expressionOrigins.count(t.tag))
        return changeInterpretation(expressionOrigins.at(t.tag),meta,via,changed);
    if(t.tag.compare(0,8,"#inline:")==0){
        auto old=t.tag.substr(8);
        const auto& from=endpoints.at(inlineGroup(old)).args;
        const auto& route=endpoints.at(inlineGroup(via)).args;
        if(from[0]==route[0]&&from[1].tag==meta){
            bool applied=templateFolds.count(old)||outputSlots.count(old);
            require(applied||t.args.size()==1,"transfer requires a unary source call");
            auto result=templateFolds.count(old)?templateFolds.at(old).result:functions.at(old).args[2].tag;
            Tree call("#inline:"+via,{t.args[0]});
            if(route[1].tag!=meta)call=Tree("#source:"+route[1].tag,{call});
            if(applied){
                Tree args("#actual");
                for(size_t i=1;i<t.args.size();++i)args.args.push_back(t.args[i]);
                call.args.push_back(move(args));
            }
            auto options=readings(call,langOf(meta),{},meta);
            string ambiguity;
            auto choice=selectReading(options,result,ambiguity);
            require(choice,"transfer result sort mismatch "+via);
            require(ambiguity.empty(),"ambiguous transfer: "+ambiguity);
            ++changed;
            return choice->plan;
        }
        return t;
    }
    if(t.args.empty())return t;
    Tree out(t.tag);
    for(auto& child:t.args)out.args.push_back(changeInterpretation(child,meta,via,changed));
    return out;
}

// Keep the prefix term's rule names and edges only. Fresh metavariables
// are solved against the new goal; no old bindings or evidence are trusted.
void transferProof(Parser& p,Script& dest){
    auto name=p.reference();
    p.expect("via");auto via=p.reference();
    require(scripts.count(name),"unknown transfer proof "+name);
    auto& src=scripts.at(name);
    require(src.system==dest.system,"transfer changes the meta system");
    require(!src.origin.tag.empty()&&src.originModule==p.module,
            "transfer needs a local concrete prefix proof with inferred arguments");
    require(endpoints.count(inlineGroup(via)),"unknown transfer route "+via);
    size_t changed=0;
    dest.origin=changeInterpretation(src.origin,dest.system,via,changed);
    require(changed,"transfer route does not match any source call");
    dest.originModule=p.module;
    auto lang=langOf(dest.system);
    dest.goal=syntax(dest.origin,lang,{});
    p.checkHeight(dest.goal);
    require(inLanguage(sortOf(dest.goal,{},lang,lang),lang),"invalid transfer goal");
    validateDomain(dest.system,dest.goal,{});
    TermState state;
    for(auto& old:src.lines){
        tick();
        Line line;
        line.at=p.location();line.reason=old.reason;
        line.citation=old.citation;line.refs=old.refs;
        const Script* lemma=line.citation?&scripts.at(line.reason):nullptr;
        auto rule=lemma?nullptr:&ruleOf(dest.system,line.reason).args;
        auto& params=lemma?lemma->params:rule->at(1);
        for(auto& param:params.args)
            line.given.emplace(param.tag,Tree("#hole:"+to_string(state.next++)));
        line.goal=replace_vars(lemma?lemma->goal:rule->at(4),line.given);
        for(size_t i=0;i<line.refs.size();++i){
            auto& premise=lemma?lemma->lines.at(i).goal:rule->at(2).args.at(i);
            unify(dest.lines.at(line.refs[i]).goal,replace_vars(premise,line.given),state.solution,line.reason);
        }
        dest.lines.push_back(move(line));
    }
    unify(dest.lines.back().goal,dest.goal,state.solution,name);
    finishTerm(p,dest,{},dest.goal,0,state);
}
