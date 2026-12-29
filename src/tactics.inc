#include "simp.inc"
// Direct recursion is checked against the declared premise patterns.
struct TacticBranch {
    Tree pattern{"_"};
    string call,discharge;
    vector<string> children;
    bool exact=false,simplify=false,apply=false;
    vector<Choice> steps;
};
struct Tactic {
    string system;
    vector<TacticBranch> branches;
    string format,certificate;
    Tree obligation;
};
map<string,Tactic> tactics;
const Tactic& tacticOf(const string& name,const string& s){
    require(tactics.count(name),"unknown tactic "+name);
    auto& t=tactics.at(name);
    require(inheritsFrom(s,t.system),"wrong tactic system "+name);
    require(t.format.empty()||!t.certificate.empty(),"unverified tactic termination "+name);
    return t;
}
void patternCtor(Tree& t,const string& lang){
    Frame guard(depth);tick();
    if(t.args.empty()&&(t.tag=="_"||t.tag[0]=='$'||numeral(t)))return;
    if(localOps.count(lang)&&t.tag.find('.')==string::npos)t.tag=lang+"."+t.tag;
    if(t.args.empty()&&!category(t.tag).empty()){t.tag="@"+t.tag;return;}
    require(signature.count(t.tag)&&owner.at(t.tag)==lang,"unknown tactic constructor "+t.tag);
    require(signature.at(t.tag).second.size()==t.args.size(),"tactic pattern arity "+t.tag);
    for(auto& child:t.args.edit())patternCtor(child,lang);
}
bool properPart(const Tree& whole,const Tree& part){
    Frame guard(depth);tick();
    for(auto& child:whole.args)
        if(child==part||properPart(child,part))return true;
    return false;
}
// Also permit a descent under an unchanged constructor, e.g. R(f(x)) -> R(x).
bool structuralCall(const Tree& whole,const Tree& part){
    if(properPart(whole,part))return true;
    if(whole.tag!=part.tag||whole.args.size()!=part.args.size())return false;
    bool smaller=false;
    for(size_t i=0;i<whole.args.size();++i){
        if(whole.args[i]==part.args[i])continue;
        if(!properPart(whole.args[i],part.args[i]))return false;
        smaller=true;
    }
    return smaller;
}
// Charge each emitted node, including repeated occurrences of the same
// argument. Arguments are opaque even when their names shadow rule variables.
Tree tacticGoal(const Tree& pattern,const Env& args){
    Frame guard(depth);tick();
    if(pattern.args.empty()&&args.count(pattern.tag))
        return tacticGoal(args.at(pattern.tag),{});
    Tree result(pattern.tag);
    for(auto& child:pattern.args)result.args.push_back(tacticGoal(child,args));
    return result;
}
void tacticDef(Parser& p){
    auto name=p.declaration();
    require(!tactics.count(name),"duplicate tactic "+name);
    p.expect("in");
    Tactic t;
    t.system=p.reference();
    auto lang=langOf(t.system);
    // The projection covers every direct self-call, including fallback branches.
    // Source pattern labels cannot collide with the reserved '#' wrappers.
    Tree calls("#CallsV1");
    string obligationName;
    if(p.take("requires")){
        obligationName=p.metaName();
        require(!expressions.count(obligationName)&&!exprTemplates.count(obligationName),
                "duplicate expr "+obligationName);
        p.expect("via");
        t.format=p.reference();
        require(representations.count(t.format),"unknown representation "+t.format);
    }
    if(localOps.count(lang))p.ops=localOps.at(lang);
    p.expect("{");
    while(!p.take("}")){
        TacticBranch b;
        if(p.take("match")){
            b.pattern=p.expr();
            expandNumbers(b.pattern,t.system,domains[t.system]);
            p.checkHeight(b.pattern);
            patternCtor(b.pattern,lang);
            p.expect("=>");
        }
        if(p.take("simp")){
            b.simplify=true;
            b.steps=simpChoices(p,t.system,b.discharge);
        }else if(p.take("apply")){
            b.apply=true;
            auto c=readChoice(p,t.system,0);
            b.steps.push_back(c);
            auto& result=conclusionOf(t.system,c);
            Env vars;
            match(result,result,vars);
            p.expect("{");
            for(size_t i=0;i<c.arity;++i){
                auto& premise=premiseOf(t.system,c,i);
                if(isdigit((unsigned char)p.peek()[0])){
                    auto n=number(p);
                    require(n>0,"expected positive tactic input");
                    Env learned;
                    match(premise,premise,learned);
                    vars.insert(learned.begin(),learned.end());
                    b.children.push_back(to_string(n));
                    p.expect(";");
                    continue;
                }
                auto child=p.reference();
                if(child==name){
                    require(structuralCall(result,premise),"non-structural recursion in tactic "+name);
                    if(!t.format.empty())calls.args.emplace_back("#Call",vector<Tree>{result,premise});
                }else tacticOf(child,t.system);
                require(boundPattern(premise,vars),"apply needs a goal-determined premise");
                b.children.push_back(child);
                p.expect(";");
            }
            p.expect("}");
            p.take(";");
            t.branches.push_back(move(b));
            continue;
        }else if(p.take("use")){
            b.call=p.reference();
            tacticOf(b.call,t.system);
        }else if(p.take("exact")){
            b.exact=true;
            std::function<void()> read=[&](){
                Frame guard(depth);tick();
                if(p.take("(")){read();p.expect(")");return;}
                auto step=readChoice(p,t.system,size_t(-1));
                auto arity=step.arity;
                b.steps.push_back(move(step));
                for(size_t i=0;i<arity;++i)read();
            };
            read();
        }else{
            p.expect("auto");
            require(p.peek()=="using","tactic auto requires using");
            b.steps=choices(p,t.system,0);
        }
        p.expect(";");
        t.branches.push_back(move(b));
    }
    require(!t.branches.empty(),"empty tactic");
    p.ops=ops;
    if(!t.format.empty()){
        require(!calls.args.empty(),"no recursive calls to certify");
        auto& layout=representations.at(t.format);
        require(!layout.wrap.tag.empty(),"termination representation needs wrap");
        t.obligation=encodeChecked(layout,calls);
        validateDomain(layout.system,t.obligation,{});
        expressions.emplace(obligationName,t.obligation);
        if(!brief)cout<<"OBLIGATION "<<name<<" in "<<layout.system<<" = "<<t.obligation<<"\n";
    }
    tactics.emplace(name,move(t));
}
void verifyTactic(Parser& p){
    auto name=p.reference();
    require(tactics.count(name),"unknown tactic "+name);
    auto& t=tactics.at(name);
    require(!t.format.empty()&&t.certificate.empty(),"no pending termination obligation");
    p.expect("by");require(p.takeProof(),"expected proof");
    auto key=p.reference();p.expect(";");
    require(scripts.count(key),"unknown qualified proof "+key);
    auto& proof=scripts.at(key);
    auto& system=representations.at(t.format).system;
    require(proof.system==system&&proof.params.args.empty()&&proof.goal==t.obligation,
            "wrong termination certificate "+key);
    require(check(system,proof.record)==t.obligation,"termination evidence mismatch");
    t.certificate=key;
    cout<<"VERIFIED "<<name<<" relative to "<<system<<" by "<<key<<"\n";
}
bool solveTactic(Parser& p,Script& script,const vector<size_t>& written,const Tree& goal,
                 const string& key,const string& name,const vector<size_t>& inputs,bool nested,bool& searched){
    auto& strategy=tacticOf(name,script.system);
    const bool verifyOnly=this->verifyOnly&&!nested;
    string selected;
    if(verifyOnly){
        require(bool(witnessInput>>selected),"missing tactic witness");
        require(witnessInput.get()==' ',"invalid tactic witness");
    }

    size_t index=0;
    std::function<bool(const Tactic&)> run=[&](const Tactic& t){
        Frame guard(depth);
        for(auto& b:t.branches){
            tick();
            Env captures;
            if(!match(b.pattern,goal,captures))continue;
            if(!b.call.empty()){
                if(run(tactics.at(b.call)))return true;
                continue;
            }
            auto id=name+"#"+to_string(++index);
            if(verifyOnly&&selected!=id)continue;
            auto solve=[&](const string& child,const Tree& sub){
                p.checkHeight(sub);
                return solveTactic(p,script,written,sub,key,child,inputs,true,searched);
            };
            if(!nested&&b.apply)beginPlan();
            if(b.apply){
                auto& c=b.steps.front();
                auto start=script.lines.size();
                Env args;
                if(!match(conclusionOf(script.system,c),goal,args))continue;
                vector<size_t> refs;
                for(size_t i=0;i<c.arity;++i){
                    auto& pat=premiseOf(script.system,c,i);
                    if(isdigit((unsigned char)b.children[i][0])){
                        auto n=stoul(b.children[i]);
                        require(n<=inputs.size(),"missing tactic input "+b.children[i]);
                        auto ref=written.at(inputs[n-1]-1);
                        if(!match(pat,script.lines[ref].goal,args))break;
                        refs.push_back(ref);
                        continue;
                    }
                    auto sub=tacticGoal(pat,args);
                    if(!solve(b.children[i],sub))break;
                    refs.push_back(script.lines.size()-1);
                }
                if(refs.size()!=c.arity){
                    script.lines.resize(start);
                    continue;
                }
                Tree evidence;
                try{
                    appendCandidate(p,script,c,goal,move(refs));
                    CheckedLines checked;
                    evidence=validateGenerated(script,start,goal,checked);
                }catch(const runtime_error&){
                    script.lines.resize(start);
                    if(verifyOnly)throw;
                    continue;
                }
                if(!nested){
                    ostringstream row;
                    row<<(verifyOnly?"":id+" ")<<key<<" "<<written.size()+1<<" "<<goal<<" := apply "<<c.token;
                    recordPlan(row.str(),evidence,"apply");
                }
                return true;
            }
            if(b.simplify){
                auto discharge=[&](const Tree& sub){return solve(b.discharge,sub);};
                if(simplifyGoal(p,script,written.size(),goal,key,b.steps,verifyOnly?"":id+" ",discharge,nested))return true;
                require(!verifyOnly,"invalid tactic witness");
                continue;
            }
            auto steps=b.steps;
            if(b.exact){
                for(auto& step:steps)if(isdigit((unsigned char)step.name[0])){
                    auto n=stoul(step.name);
                    require(n&&n<=inputs.size(),"missing tactic input "+step.name);
                    step.token=step.name=to_string(inputs[n-1]);
                }
            }else for(auto n:inputs)steps.push_back({to_string(n),to_string(n),0});
            searched|=!b.exact;
            if(tryPlan(p,script,written,goal,key,move(steps),b.exact,verifyOnly?"":id+" ",nested))return true;
            require(!verifyOnly,"invalid tactic witness");
        }
        return false;
    };
    if(!run(strategy)){
        if(nested)return false;
        if(verifyOnly)throw runtime_error("unknown tactic witness branch "+selected);
        if(searched)throw Limit{};
        throw runtime_error("no successful tactic branch "+name);
    }
    return true;
}
bool runStrategy(Parser& p,Script& script,const vector<size_t>& written,const Tree& goal,const string& key){
    if(autoRequest(p,script.system)){
        if(!tryPlan(p,script,written,goal,key,choices(p,script.system,written.size())))throw Limit{};
        return true;
    }
    if(p.peek()=="simp"){
        for(auto& r:systems.at(script.system).args)
            if(r.tag=="Rule"&&r.args[0].tag=="simp")return false;
        ++p.pos;
        string discharge;
        auto steps=simpChoices(p,script.system,discharge);
        bool searched=false;
        auto solve=[&](const Tree& sub){
            return solveTactic(p,script,written,sub,key,discharge,{},true,searched);
        };
        if(!simplifyGoal(p,script,written.size(),goal,key,steps,"",solve)){
            if(searched)throw Limit{};
            throw runtime_error("simplification failed");
        }
        return true;
    }
    bool explicitCall=p.peek()=="tactic";
    if(!explicitCall&&(!tactics.count(p.qualify(p.peek()))||Parser::proofKeyword(p.peek())))return false;
    for(auto& r:systems.at(script.system).args)
        if(r.tag=="Rule"&&r.args[0].tag==p.peek())return false;
    if(explicitCall)++p.pos;
    auto name=p.reference();
    tacticOf(name,script.system);
    vector<size_t> inputs;
    if(p.take("from"))do{
        auto n=number(p);
        require(n&&n<=written.size(),"expected earlier line");
        inputs.push_back(n);
    }while(p.take(","));
    bool searched=false;
    return solveTactic(p,script,written,goal,key,name,inputs,false,searched);
}
