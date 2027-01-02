// Only fresh holes are flexible. Enclosing schema parameters are rigid.
struct Pending {
    int row;
    Tree goal;
    string reason;
};
struct TermState {
    Env solution;
    size_t next=0;
    bool explicitBindings=false;
    vector<Pending> pending;
};
bool hole(const Tree& t)const{return t.tag.compare(0,6,"#hole:")==0;}
const Tree& deref(const Tree& t,const Env& solution){
    auto node=&t;
    while(hole(*node)&&solution.count(node->tag)){
        tick();
        node=&solution.at(node->tag);
    }
    return *node;
}
void occursCheck(const string& name,const Tree& t,const Env& solution){
    Frame guard(depth);tick();
    auto& u=deref(t,solution);
    require(u.tag!=name,"cyclic proof term substitution");
    for(auto& child:u.args)occursCheck(name,child,solution);
}
void unify(const Tree& x,const Tree& y,Env& solution,const string& reason){
    Frame guard(depth);tick();
    auto& a=deref(x,solution);
    auto& b=deref(y,solution);
    if(hole(a)||hole(b)){
        if(a.tag==b.tag)return;
        auto& name=hole(a)?a.tag:b.tag;
        auto& value=hole(a)?b:a;
        occursCheck(name,value,solution);
        solution.emplace(name,value);
        return;
    }
    require(a.tag==b.tag&&a.args.size()==b.args.size(),"proof term mismatch at "+reason);
    for(size_t i=0;i<a.args.size();++i)unify(a.args[i],b.args[i],solution,reason);
}
Tree materialize(const Tree& t,const Env& solution,const string& why){
    Frame guard(depth);tick();
    auto& u=deref(t,solution);
    require(!hole(u),"cannot infer "+why+": supply an explicit argument with 'with'");
    Tree out(u.tag);out.abbreviation=u.abbreviation;
    for(auto& child:u.args)out.args.push_back(materialize(child,solution,why));
    return out;
}
Tree previewGoal(const Tree& t,const Env& env){
    Frame guard(depth);tick();
    auto& u=deref(t,env);
    if(hole(u))return Tree("?"+u.tag.substr(6));
    Tree result(u.tag);result.abbreviation=u.abbreviation;
    for(auto& child:u.args)result.args.push_back(previewGoal(child,env));
    return result;
}
// Only expose facts from a fully checked prefix. The unfinished suffix is
// discarded, including any temporary line indices created by readTerm.
[[noreturn]] void showGoals(Parser& p,Script& script,const vector<size_t>& written,
                           size_t start,const TermState& state){
    script.lines.resize(start);
    CheckedLines checked;
    if(start)extendChecked(checked,script,{},{},"");
    auto row=state.pending.front().row;
    OpenGoals draft{p.file,"Incomplete: "+p.file+":"+to_string(row)+": ",{}};
    string context="Target in "+script.system+": "+surface(script.goal,script.system);
    for(size_t i=0;i<written.size();++i){
        auto& line=script.lines.at(written[i]);
        auto fact=to_string(i+1)+". "+surface(line.goal,script.system);
        context+="\n"+fact;
        if(line.at.rfind(p.file+":",0)==0)
            draft.views[stoi(line.at.substr(p.file.size()+1))]="Checked in "+script.system+"\n"+fact;
    }
    draft.message+=context;
    size_t n=0;
    for(auto& pending:state.pending){
        string label=pending.reason.empty()?"Goal "+to_string(++n):pending.reason;
        auto goal="\n"+label+" |- "+surface(previewGoal(pending.goal,state.solution),script.system);
        draft.message+=goal;
        auto& view=draft.views[pending.row];
        if(view.empty())view=context;
        view+=goal;
    }
    throw draft;
}
// Read the number of children from the declared premises, not the formula parameters.
size_t readTerm(Parser& p,Script& script,const Types& vars,const vector<size_t>& written,
                TermState& state,const Tree& wanted){
    Frame guard(depth);tick();
    if(p.peek()=="?"||(!p.file.empty()&&p.peek()=="<end>")){
        require(vars.empty(),"open goals require a concrete proof");
        state.pending.push_back({p.tokens.at(p.pos).second,wanted,{}});
        p.take("?");
        return script.lines.size(); // never dereferenced, showGoals discards the suffix
    }
    if(p.take("(")){
        auto i=readTerm(p,script,vars,written,state,wanted);
        p.expect(")");
        return i;
    }
    if(isdigit((unsigned char)p.peek()[0])){
        auto n=number(p);
        require(n>0&&n<=written.size(),"expected earlier line");
        auto i=written[n-1];
        unify(script.lines[i].goal,wanted,state.solution,"line "+to_string(n));
        return i;
    }
    Line line;line.at=p.location();
    auto& s=script.system;
    line.citation=p.citation();
    if(!line.citation)p.take("rule");
    line.reason=line.citation?p.reference():p.name();
    const Script* src=nullptr;
    if(line.citation){
        require(scripts.count(line.reason),"unknown qualified proof "+line.reason);
        src=&scripts.at(line.reason);
        requireProofSource(s,src->system);
    }
    const auto* rule=src?nullptr:&ruleOf(s,line.reason).args;
    auto& params=src?src->params:rule->at(1);
    auto& goal=src?src->goal:rule->at(4);
    auto arity=src?src->premises:rule->at(2).args.size();
    lineBindings(p,line,params,langOf(s),vars,s);
    if(!line.given.empty())state.explicitBindings=true;
    require(line.contexts.empty(),"use via context on a numbered rule line");
    for(auto& param:params.args)
        if(!line.given.count(param.tag))
            line.given.emplace(param.tag,Tree("#hole:"+to_string(state.next++)));
    line.goal=replace_vars(goal,line.given);
    unify(line.goal,wanted,state.solution,line.reason);
    for(size_t i=0;i<arity;++i){
        auto premise=replace_vars(src?src->lines[i].goal:rule->at(2).args[i],line.given);
        line.refs.push_back(readTerm(p,script,vars,written,state,premise));
    }
    script.lines.push_back(move(line));
    return script.lines.size()-1;
}
// A free intermediate parameter can have several declared sort constraints.
// Use only a unique compatible leaf of the written goal, never invent a symbol.
void goalLeaves(const Tree& t,const Types& vars,map<string,string>& leaves){
    Frame guard(depth);tick();
    if(t.args.empty())leaves[t.tag]=sortOf(t,vars);
    for(auto& child:t.args)goalLeaves(child,vars,leaves);
}
// Suggest a witness only. Syntax.instance still checks every occurrence,
// including capture and shadowing, when the completed step is verified.
const Tree* replacementAt(const Tree& before,const Tree& after,const Tree& x,const Env& env){
    Frame guard(depth);tick();
    auto& a=deref(before,env);
    auto& b=deref(after,env);
    if(hole(a)||hole(b))return nullptr;
    if(a==x)return &b;
    if(a.tag!=b.tag||a.args.size()!=b.args.size())return nullptr;
    if(binders.count(a.tag)){
        auto& slots=binding.at(a.tag);
        for(size_t i=0;i<a.args.size();++i){
            if(slots.names.count(i))continue;
            bool shadow=false;
            for(auto j:slots.active(i)){
                auto& bound=deref(a.args[j],env);
                if(hole(bound)||bound==x){shadow=true;break;}
            }
            if(shadow)continue;
            if(auto value=replacementAt(a.args[i],b.args[i],x,env))return value;
        }
        return nullptr;
    }
    for(size_t i=0;i<a.args.size();++i)
        if(auto value=replacementAt(a.args[i],b.args[i],x,env))return value;
    return nullptr;
}
void finishTerm(Parser& p,Script& script,const Types& vars,const Tree& goal,
                size_t start,TermState& state){
    map<string,set<string>> constraints;
    for(size_t i=start;i<script.lines.size();++i){
        auto& line=script.lines[i];
        if(!line.citation)for(auto& call:ruleOf(script.system,line.reason).args[3].args){
            if(call.tag!="Syntax.instance"||call.args[3].tag.rfind("$#result",0)!=0)continue;
            auto inst=replace_vars(call,line.given);
            auto& arg=deref(inst.args[2],state.solution);
            auto& name=deref(inst.args[1],state.solution);
            if(!hole(arg)||name.tag.empty()||name.tag[0]!='@')continue;
            if(auto candidate=replacementAt(inst.args[0],inst.args[3],name,state.solution))
                unify(arg,*candidate,state.solution,line.reason);
        }
        auto& params=line.citation?scripts.at(line.reason).params:ruleOf(script.system,line.reason).args[1];
        for(auto& param:params.args){
            auto& value=deref(line.given.at(param.tag),state.solution);
            if(hole(value))constraints[value.tag].insert(param.args[0].tag);
        }
    }
    map<string,string> leaves;
    if(!constraints.empty())goalLeaves(goal,vars,leaves);
    for(auto& entry:constraints){
        string chosen;
        for(auto& leaf:leaves){
            tick();
            if(!all_of(entry.second.begin(),entry.second.end(),
                      [&](const string& sort){return accepts(leaf.second,sort);}))continue;
            if(!chosen.empty()){chosen.clear();break;}
            chosen=leaf.first;
        }
        if(!chosen.empty())state.solution.emplace(entry.first,Tree(chosen));
    }
    for(size_t i=start;i<script.lines.size();++i){
        auto& line=script.lines[i];
        auto& params=line.citation?scripts.at(line.reason).params:ruleOf(script.system,line.reason).args[1];
        for(auto& param:params.args){
            auto& value=line.given.at(param.tag);
            value=materialize(value,state.solution,line.reason+" "+param.tag);
            require(accepts(sortOf(value,vars),param.args[0].tag),"proof term sort mismatch "+line.reason);
        }
        line.goal=materialize(line.goal,state.solution,line.reason);
        p.checkHeight(line.goal);
        validateDomain(script.system,line.goal,vars);
    }
}

void proofTerm(Parser& p,Script& script,const Types& vars,const vector<size_t>& written,
               const Tree& goal,Tree* origin=nullptr){
    TermState state;
    auto start=script.lines.size();
    readTerm(p,script,vars,written,state,goal);
    if(!state.pending.empty())showGoals(p,script,written,start,state);
    require(script.lines.size()>start,"expected a rule or proof at root");
    finishTerm(p,script,vars,goal,start,state);
    // Preserve the written spelling only after checking the inferred result.
    if(script.lines.back().goal==goal)script.lines.back().goal=goal;
    if(origin&&!state.explicitBindings&&!origin->tag.empty()){
        script.origin=move(*origin);
        script.originModule=p.module;
    }
}
