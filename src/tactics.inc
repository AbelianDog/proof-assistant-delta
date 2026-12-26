#include "simp.inc"
// An ordered, acyclic strategy. No branch can publish a proof directly.
struct TacticBranch {
    Tree pattern{"_"};
    string call;
    bool exact=false,simplify=false;
    vector<Choice> steps;
};
struct Tactic { string system; vector<TacticBranch> branches; };
map<string,Tactic> tactics;
const Tactic& tacticOf(const string& name,const string& s)const{
    require(tactics.count(name),"unknown tactic "+name);
    auto& t=tactics.at(name);
    require(t.system==s,"wrong tactic system "+name);
    return t;
}
void patternCtor(Tree& t,const string& lang){
    Frame guard(depth);tick();
    if(t.args.empty()&&(t.tag=="_"||t.tag[0]=='$'||numeral(t)))return;
    if(localOps.count(lang)&&t.tag.find('.')==string::npos)t.tag=lang+"."+t.tag;
    if(t.args.empty()&&!category(t.tag).empty()){t.tag="@"+t.tag;return;}
    require(signature.count(t.tag)&&owner.at(t.tag)==lang,"unknown tactic constructor "+t.tag);
    require(signature.at(t.tag).second.size()==t.args.size(),"tactic pattern arity "+t.tag);
    for(auto& child:t.args)patternCtor(child,lang);
}
void tacticDef(Parser& p){
    auto name=p.declaration();
    require(!tactics.count(name),"duplicate tactic "+name);
    p.expect("in");
    Tactic t;
    t.system=p.reference();
    auto lang=langOf(t.system);
    if(localOps.count(lang))p.ops=localOps.at(lang);
    p.expect("{");
    while(!p.take("}")){
        TacticBranch b;
        if(p.take("match")){
            b.pattern=p.expr();
            patternCtor(b.pattern,lang);
            p.expect("=>");
        }
        if(p.take("simp")){
            b.simplify=true;
            b.steps=simpChoices(p,t.system);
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
    tactics.emplace(name,move(t));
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
        auto steps=simpChoices(p,script.system);
        require(simplifyGoal(p,script,written.size(),goal,key,steps,""),"simplification failed");
        return true;
    }
    if(p.peek()!="tactic")return false;
    for(auto& r:systems.at(script.system).args)
        if(r.tag=="Rule"&&r.args[0].tag=="tactic")return false;
    ++p.pos;
    auto name=p.reference();
    auto& strategy=tacticOf(name,script.system);
    require(script.params.args.empty(),"tactic requires a concrete proof");
    vector<size_t> inputs;
    if(p.take("from"))do{
        auto n=number(p);
        require(n&&n<=written.size(),"expected earlier line");
        inputs.push_back(n);
    }while(p.take(","));
    string selected;
    if(verifyOnly){
        require(bool(witnessInput>>selected),"missing tactic witness");
        require(witnessInput.get()==' ',"invalid tactic witness");
    }
    bool searched=false;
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
            if(b.simplify){
                if(simplifyGoal(p,script,written.size(),goal,key,b.steps,verifyOnly?"":id+" "))return true;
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
            if(tryPlan(p,script,written,goal,key,move(steps),b.exact,verifyOnly?"":id+" "))return true;
            require(!verifyOnly,"invalid tactic witness");
        }
        return false;
    };
    if(!run(strategy)){
        if(verifyOnly)throw runtime_error("unknown tactic witness branch "+selected);
        if(searched)throw Limit{};
        throw runtime_error("no successful tactic branch "+name);
    }
    return true;
}
