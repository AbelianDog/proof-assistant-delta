// A binary conclusion only proposes an oriented replacement. The selected
// transport and closing rules must justify the resulting ordinary script.
bool boundPattern(const Tree& t,const Env& vars){
    Frame guard(depth);tick();
    if(t.tag.front()=='$')return vars.count(t.tag);
    for(auto& child:t.args)if(!boundPattern(child,vars))return false;
    return true;
}
struct SimpDefaults {
    Choice transport,finish;
    vector<Choice> rules;
};
map<string,SimpDefaults> simpDefaults;
SimpDefaults inheritedSimp(string system){
    SimpDefaults result;
    for(;;){
        auto it=simpDefaults.find(system);
        if(it!=simpDefaults.end()){
            auto& local=it->second;
            if(result.transport.token.empty()&&!local.transport.token.empty()){
                result.transport=local.transport;
                result.finish=local.finish;
            }
            if(result.rules.empty())result.rules=local.rules;
        }
        if(!parent.count(system))return result;
        system=parent.at(system);
    }
}
void validateSimp(const string& system,const vector<Choice>& rules,bool conditional){
    for(auto& c:rules){
        auto& eq=conclusionOf(system,c);
        require((!c.arity||conditional)&&eq.args.size()==2,"simp needs a premise-free binary conclusion");
        auto& lhs=eq.args[0];
        require(lhs.tag.front()!='$'&&lhs.tag!="_","simp needs a fixed head");
        Env vars;
        match(lhs,lhs,vars);
        require(boundPattern(eq.args[1],vars),"unbound simp parameter");
        for(size_t i=0;i<c.arity;++i)
            require(boundPattern(premiseOf(system,c,i),vars),"unbound simp premise");
    }
}
void simpDef(Parser& p){
    p.expect("in");
    auto system=p.reference();
    langOf(system);
    require(p.module.empty()||system.rfind(p.module+".",0)==0,"configure simp in the owning module");
    auto& local=simpDefaults[system];
    if(p.take("via")){
        require(local.transport.token.empty(),"duplicate simp transport");
        local.transport=readChoice(p,system,0);
        require(local.transport.arity==2,"simp transport needs two premises");
        p.expect("close");
        local.finish=readChoice(p,system,0);
        require(!local.finish.arity,"simp closer needs zero premises");
    }else{
        p.expect("using");
        require(local.rules.empty(),"duplicate simp rules");
        local.rules=choiceList(p,system,0);
        require(!local.rules.empty(),"empty simp rules");
        validateSimp(system,local.rules,false);
    }
    p.expect(";");
}
vector<Choice> simpChoices(Parser& p,const string& system,string& discharge){
    auto defaults=inheritedSimp(system);
    bool explicitVia=p.take("via");
    auto transport=explicitVia?readChoice(p,system,0):defaults.transport;
    require(!transport.token.empty(),"missing simp transport");
    require(transport.arity==2,"simp transport needs two premises");
    auto rules=p.take("using")?choiceList(p,system,0):move(defaults.rules);
    require(!rules.empty(),"empty simp rules");
    if(p.take("discharge")){
        discharge=p.reference();
        tacticOf(discharge,system);
    }
    validateSimp(system,rules,!discharge.empty());
    auto finish=defaults.finish;
    if(explicitVia||p.peek()=="close"){
        p.expect("close");
        finish=readChoice(p,system,0);
    }
    require(!finish.arity,"simp closer needs zero premises");
    rules.insert(rules.begin(),finish);
    rules.insert(rules.begin(),transport);
    return rules;
}
bool simplifyGoal(Parser& p,Script& script,size_t written,const Tree& goal,const string& key,
                  const vector<Choice>& steps,const string& branch,
                  const std::function<bool(const Tree&)>& discharge,bool nestedStrategy=false){
    const bool verifyOnly=this->verifyOnly&&!nestedStrategy;
    if(!nestedStrategy)beginPlan();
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
    if(start&&script.params.args.empty())extendChecked(checked,script,{},{},{});
    struct Rewrite { Tree before; size_t fact; };
    vector<Rewrite> chain;
    // Save the old root before taking any mutable child references.
    Tree current=goal, before;
    ostringstream row;
    row<<branch<<key<<" "<<written+1<<" "<<goal<<" := simp "<<steps[0].token;
    std::function<bool(Tree&)> rewrite=[&](Tree& t){
        Frame guard(depth);tick();
        for(auto& child:t.args.edit())if(rewrite(child))return true;
        for(size_t i=2;i<steps.size();++i){
            tick();
            auto& pattern=conclusionOf(script.system,steps[i]);
            Env env;
            if(!match(pattern.args[0],t,env))continue;
            charge(pattern,env);
            Tree fact=replace_vars(pattern,env);
            if(t==fact.args[1])continue;
            // Prove the conditions and the fact before changing the goal.
            // A rejected fact leaves no lines behind and permits a later rule.
            auto mark=script.lines.size();
            vector<size_t> refs;
            for(size_t j=0;j<steps[i].arity;++j){
                auto& patternGoal=premiseOf(script.system,steps[i],j);
                charge(patternGoal,env);
                auto sub=replace_vars(patternGoal,env);
                p.checkHeight(sub);
                if(!discharge(sub))break;
                refs.push_back(script.lines.size()-1);
            }
            if(refs.size()!=steps[i].arity){
                script.lines.resize(mark);
                continue;
            }
            try{
                appendCandidate(p,script,steps[i],fact,move(refs));
                validateGenerated(script,mark,fact,checked);
            }catch(const runtime_error&){
                script.lines.resize(mark);
                if(script.params.args.empty())checked.truncate(mark);
                continue;
            }
            charge(current,{});
            chain.push_back({before,script.lines.size()-1});
            t=fact.args[1];
            row<<" "<<steps[i].token;
            return true;
        }
        return false;
    };
    for(;;){
        before=current;
        if(!rewrite(current))break;
        if(chain.size()>64)throw Limit{};
        p.checkHeight(current);
        for(auto& step:chain)if(current==step.before)throw Limit{};
    }
    Tree evidence;
    try{
        appendCandidate(p,script,steps[1],current,{});
        for(auto it=chain.rbegin();it!=chain.rend();++it){
            auto previous=script.lines.size()-1;
            appendCandidate(p,script,steps[0],it->before,{it->fact,previous});
        }
        evidence=validateGenerated(script,start,goal,checked);
    }catch(const runtime_error&){
        script.lines.resize(start);
        if(verifyOnly)throw;
        return false;
    }
    row<<" close "<<steps[1].token;
    if(!nestedStrategy)recordPlan(row.str(),evidence,"simp");
    return true;
}
