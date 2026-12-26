// A binary conclusion only proposes an oriented replacement. The selected
// transport and closing rules must justify the resulting ordinary script.
const Tree& simpConclusion(const string& system,const Choice& c)const{
    return c.citation?scripts.at(c.name).goal:ruleOf(system,c.name).args[4];
}
vector<Choice> simpChoices(Parser& p,const string& system){
    p.expect("via");
    auto transport=readChoice(p,system,0);
    require(transport.arity==2,"simp transport needs two premises");
    p.expect("using");
    auto rules=p.list([&]{return readChoice(p,system,0);});
    require(!rules.empty(),"empty simp rules");
    for(auto& c:rules){
        auto& eq=simpConclusion(system,c);
        require(!c.arity&&eq.args.size()==2,"simp needs a premise-free binary conclusion");
        auto& lhs=eq.args[0];
        require(lhs.tag.front()!='$'&&lhs.tag!="_","simp needs a fixed head");
        Env vars;
        match(lhs,lhs,vars);
        std::function<void(const Tree&)> checkVars=[&](const Tree& t){
            if(t.tag.front()=='$')require(vars.count(t.tag),"unbound simp parameter "+t.tag);
            for(auto& child:t.args)checkVars(child);
        };
        checkVars(eq.args[1]);
    }
    p.expect("close");
    auto finish=readChoice(p,system,0);
    require(!finish.arity,"simp closer needs zero premises");
    rules.insert(rules.begin(),finish);
    rules.insert(rules.begin(),transport);
    return rules;
}
bool simplifyGoal(Parser& p,Script& script,size_t written,const Tree& goal,const string& key,
                  const vector<Choice>& steps,const string& branch){
    require(script.params.args.empty(),"simp requires a concrete proof");
    auto start=script.lines.size();
    // Bound retained intermediate syntax even for duplicating rewrites.
    size_t remaining=65536;
    std::function<void(const Tree&,const Env&)> charge=[&](const Tree& t,const Env& env){
        Frame guard(depth);tick();
        if(!remaining)throw Limit{};
        --remaining;
        if(t.args.empty()&&env.count(t.tag))charge(env.at(t.tag),{});
        else for(auto& child:t.args)charge(child,env);
    };
    charge(goal,{});
    CheckedLines checked;
    if(start)extendChecked(checked,script,{},{},{});
    struct Rewrite { Tree before,fact; size_t rule; };
    vector<Rewrite> chain;
    Tree current=goal;
    ostringstream row;
    row<<branch<<key<<" "<<written+1<<" "<<goal<<" := simp "<<steps[0].token;
    std::function<bool(Tree&)> rewrite=[&](Tree& t){
        Frame guard(depth);tick();
        for(auto& child:t.args)if(rewrite(child))return true;
        for(size_t i=2;i<steps.size();++i){
            tick();
            auto& pattern=simpConclusion(script.system,steps[i]);
            Env env;
            if(!match(pattern.args[0],t,env))continue;
            charge(pattern,env);
            Tree fact=replace_vars(pattern,env);
            if(t==fact.args[1])continue;
            charge(current,{});
            chain.push_back({current,fact,i});
            t=move(fact.args[1]);
            row<<" "<<steps[i].token;
            return true;
        }
        return false;
    };
    while(rewrite(current)){
        if(chain.size()>64)throw Limit{};
        p.checkHeight(current);
        for(auto& step:chain)if(current==step.before)throw Limit{};
    }
    auto append=[&](const Choice& c,const Tree& result,vector<size_t> refs){
        Line line;
        line.at=p.location();
        line.reason=c.name;
        line.citation=c.citation;
        line.goal=result;
        line.refs=move(refs);
        validateDomain(script.system,result,{});
        // A zero-premise schema needs explicit arguments during replay.
        if(c.citation&&!c.arity)
            require(match(scripts.at(c.name).goal,result,line.given),"simp schema mismatch");
        script.lines.push_back(move(line));
    };
    try{
        append(steps[1],current,{});
        for(auto it=chain.rbegin();it!=chain.rend();++it){
            auto previous=script.lines.size()-1;
            append(steps[it->rule],it->fact,{});
            append(steps[0],it->before,{previous+1,previous});
        }
        extendChecked(checked,script,{},{},{});
        require(checked.goals.back()==goal,"simp goal mismatch");
    }catch(const runtime_error&){
        script.lines.resize(start);
        if(verifyOnly)throw;
        return false;
    }
    row<<" close "<<steps[1].token;
    if(!witnessPath.empty()){
        ostringstream entry;
        entry<<row.str()<<" | "<<checked.records.back();
        if(verifyOnly){
            string saved;
            require(bool(getline(witnessInput,saved))&&saved==entry.str(),"simp witness mismatch");
        }else witnessOutput<<entry.str()<<"\n";
    }
    if(!brief)cout<<(verifyOnly?"REPLAY ":"FOUND ")<<row.str()<<"\n";
    return true;
}
