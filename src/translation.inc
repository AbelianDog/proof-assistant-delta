// A proof map is a table of target scripts, indexed by source rule.
struct Plan {
    string source,target,formula;
    map<string,string> cases;
    set<string> shared;
    map<string,Env> inputs;
    vector<string> stages;
};
map<string,Plan> plans;

// Only earlier, explicitly selected maps can be composed. Check the
// intermediate system even if two systems have identical languages.
void route(Parser& p,const string& group,const string& s,const string& d,bool identity){
    auto local=p.name(),key=group+"."+local;
    require(systems.count(s)&&local.find('.')==string::npos&&!functions.count(key)&&!templateFolds.count(key)&&
            !plans.count(key)&&!signature.count(key)&&!macros.count(key),"invalid route name "+key);
    string input,output;
    Tree body("$value");
    if(identity){
        require(s==d,"identity requires the same system");
        p.expect(":");input=output=p.reference();p.expect(";");
        if(input=="Proof"){
            plans.emplace(key,Plan{s,d,"",{},{},{},{}});
            return;
        }
        require(inLanguage(input,langOf(s)),"foreign identity sort "+input);
    }else{
        p.expect("=");auto first=p.reference();p.expect("then");auto second=p.reference();p.expect(";");
        auto ends=[&](const string& name)->const vector<Tree>&{
            auto dot=name.rfind('.');
            auto owner=name.substr(0,dot);
            require(dot!=string::npos&&endpoints.count(owner)&&(functions.count(name)||plans.count(name)),
                    "expected earlier qualified map "+name);
            return endpoints.at(owner).args;
        };
        auto& a=ends(first);auto& b=ends(second);
        require(a[0].tag==s&&a[1]==b[0]&&b[1].tag==d,"composition endpoint mismatch "+key);
        require(plans.count(first)==plans.count(second),"cannot mix proof and expression maps");
        if(plans.count(first)){
            plans.emplace(key,Plan{s,d,"",{},{},{},{first,second}});
            return;
        }
        auto& f=functions.at(first).args;auto& g=functions.at(second).args;
        require(f[1].args.size()==1&&g[1].args.size()==1,"composition requires unary maps");
        input=f[1].args[0].args[0].tag;output=g[2].tag;
        auto& mid=f[2].tag;auto& wanted=g[1].args[0].args[0].tag;
        require(inLanguage(input,langOf(s))&&inLanguage(mid,langOf(a[1].tag))&&
                inLanguage(wanted,langOf(a[1].tag))&&accepts(mid,wanted)&&inLanguage(output,langOf(d)),
                "composition sort mismatch "+key);
        body=Tree(second,{Tree(first,{body})});
    }
    Tree params("Params",{Tree("$value",{Tree(input)})});
    functions.emplace(key,Tree("Function",{Tree(key),move(params),Tree(output),Tree("$value"),
                                           Tree("Case",{Tree("_"),move(body)})}));
}

void proofMap(Parser& p,const string& group,const string& s,const string& d){
    auto local=p.name(),key=group+"."+local;
    require(systems.count(s)&&local.find('.')==string::npos&&!functions.count(key)&&!templateFolds.count(key)&&!plans.count(key),
            "invalid or duplicate proof map "+key);
    p.expect("via");
    Plan plan{s,d,group+"."+p.name(),{},{},{},{}};
    require(functions.count(plan.formula)&&functions.at(plan.formula).args[1].args.size()==1,
            "expected earlier unary formula map");
    string common;
    p.expect("{");
    while(!p.take("}")){
        bool shared=p.take("shared");
        string rule;
        if(shared)p.expect("axioms");
        else{rule=p.name();ruleOf(s,rule);}
        p.expect("=>");auto name=p.reference();
        require(scripts.count(name)&&scripts.at(name).system==d,"expected target proof "+name);
        if(!shared&&p.take("with")){
            auto& params=ruleOf(s,rule).args[1].args;
            auto& slots=scripts.at(name).params.args;
            do{
                auto slot=p.metaName();p.expect(":");p.expect("=");
                require(any_of(slots.begin(),slots.end(),[&](const Tree& v){return v.tag==slot;}),
                        "unknown template parameter "+slot);
                string fn;
                if(p.peek()!="$"){
                    fn=group+"."+p.name();p.expect("(");
                    require(functions.count(fn)&&functions.at(fn).args[1].args.size()==1,
                            "expected earlier unary map "+fn);
                }
                auto field=p.metaName();
                require(any_of(params.begin(),params.end(),[&](const Tree& v){return v.tag==field;}),
                        "unknown source parameter "+field);
                Tree value(field);
                if(!fn.empty()){p.expect(")");value=Tree(fn,{Tree(field)});}
                require(plan.inputs[rule].emplace(slot,move(value)).second,"duplicate template parameter "+slot);
            }while(p.take(","));
        }
        p.expect(";");
        if(shared){
            require(common.empty(),"duplicate shared axioms");
            common=name;
        }else require(plan.cases.emplace(rule,name).second,"duplicate case "+rule);
    }
    for(auto& r:systems.at(s).args)if(r.tag=="Rule"){
        auto label=r.args[0].tag;
        if(!plan.cases.count(label)){
            bool same=false;
            if(!common.empty()&&r.args[2].args.empty()&&r.args[3].args.empty())
                for(auto& t:systems.at(d).args)if(t==r)same=true;
            require(same,"missing proof case "+label);
            plan.cases[label]=common;
            plan.shared.insert(label);
        }
        auto count=plan.shared.count(label)?1:r.args[2].args.size();
        require(scripts.at(plan.cases.at(label)).premises==count,"proof case premise count "+label);
    }
    plans.emplace(key,move(plan));
}

// The input is a previously checked proof. Every output node must realize
// the specified formula image, including nodes discarded by a later template.
struct Image { Tree goal,record; };
Image imageOf(const Plan& plan,const Tree& source){
    Frame frame(depth);tick();
    auto& step=source.args;
    auto& label=step[1].tag;
    auto& rule=ruleOf(plan.source,label).args;
    Env args;
    for(size_t i=0;i<rule[1].args.size();++i)args[rule[1].args[i].tag]=step[2].args[i];
    auto original=replace_vars(rule[4],args);
    auto goal=eval(Tree(plan.formula,{Tree("#input")}),Env{{"#input",original}});
    vector<Image> children;
    if(plan.shared.count(label)){
        Tree leaf=source;
        retag(leaf,Tree(plan.target));
        require(check(plan.target,leaf)==original,"shared axiom mismatch");
        children.push_back({original,move(leaf)});
    }else for(auto& child:step[3].args)children.push_back(imageOf(plan,child));

    auto& script=scripts.at(plan.cases.at(label));
    Env bindings;
    auto explicitArgs=plan.inputs.find(label);
    if(explicitArgs!=plan.inputs.end())
        for(auto& field:explicitArgs->second)bindings[field.first]=eval(field.second,args);
    require(match(script.goal,goal,bindings),"translated conclusion mismatch "+label);
    vector<const Tree*> evidence;
    for(size_t i=0;i<children.size();++i){
        require(match(script.lines[i].goal,children[i].goal,bindings),"translated premise mismatch "+label);
        evidence.push_back(&children[i].record);
    }
    for(auto& v:script.params.args){
        require(bindings.count(v.tag),"cannot infer proof map parameter "+v.tag);
        typed(bindings.at(v.tag),v.args[0].tag);
    }
    auto record=replay(script,bindings,evidence);
    // replay verifies each new step and its conclusion. Recheck the entire
    // tree once at registration instead of traversing all descendants here.
    return {move(goal),move(record)};
}
// No intermediate proof name is registered. Each stage must independently
// produce a checked proof of its own formula image.
Image runPlan(const string& key,const Tree& source){
    Frame frame(depth);tick();
    auto& plan=plans.at(key);
    if(!plan.stages.empty()){
        auto mid=runPlan(plan.stages[0],source);
        return runPlan(plan.stages[1],mid.record);
    }
    if(plan.formula.empty()){
        chargeProof(source);
        return {check(plan.target,source),source};
    }
    auto image=imageOf(plan,source);
    require(check(plan.target,image.record)==image.goal,"translated proof mismatch "+key);
    return image;
}
void translatedProof(Parser& p,const string& group){
    auto name=p.name();p.expect("=");auto key=group+"."+p.name();
    require(plans.count(key),"unknown proof map "+key);
    auto& plan=plans.at(key);
    p.expect("(");auto input=p.reference();p.expect(")");p.expect(";");
    require(scripts.count(input)&&scripts.at(input).system==plan.source&&
            scripts.at(input).params.args.empty(),"expected concrete source proof "+input);
    auto dest=p.proofKey(plan.target,name);
    require(name.find('.')==string::npos&&!scripts.count(dest),"duplicate or invalid proof "+dest);
    auto image=runPlan(key,scripts.at(input).record);
    Script result;
    result.system=plan.target;result.goal=move(image.goal);result.record=move(image.record);
    scripts.emplace(dest,move(result));
    cout<<"PASS "<<dest<<" from "<<input<<" via "<<key<<"\n";
}

// Record the resolved cases and the transitive template bodies, not source locations.
Tree quotePlan(const string& key){
    Frame frame(depth);tick();
    auto& plan=plans.at(key);
    if(plan.formula.empty()){
        Tree route(plan.stages.empty()?"IdentityProof":"ComposeProof",{Tree(key),Tree(plan.source),Tree(plan.target)});
        Tree links("Dependencies");
        set<string> pending,done;
        for(auto& stage:plan.stages){
            route.args.emplace_back(stage);
            pending.insert(stage);
        }
        // Preserve order in the route, but quote each referenced plan only once.
        while(!pending.empty()){
            tick();
            auto name=*pending.begin();pending.erase(pending.begin());
            if(!done.insert(name).second)continue;
            auto& nested=plans.at(name);
            if(nested.stages.empty())links.args.push_back(quotePlan(name));
            else{
                Tree entry("ComposeProof",{Tree(name),Tree(nested.source),Tree(nested.target)});
                for(auto& stage:nested.stages){
                    entry.args.emplace_back(stage);
                    pending.insert(stage);
                }
                links.args.push_back(move(entry));
            }
        }
        return {"Code",{move(route),move(links)}};
    }
    Tree code("ProofMap",{Tree(key),systems.at(plan.source),systems.at(plan.target),Tree(plan.formula)});
    set<string> pending,done;
    for(auto& c:plan.cases){
        code.args.emplace_back(plan.shared.count(c.first)?"Shared":"Case",vector<Tree>{Tree(c.first),Tree(c.second)});
        auto inputs=plan.inputs.find(c.first);
        if(inputs!=plan.inputs.end())
            for(auto& field:inputs->second)
                code.args.edit().back().args.emplace_back("Bind",vector<Tree>{Tree(field.first),field.second});
        pending.insert(c.second);
    }
    while(!pending.empty()){
        auto name=*pending.begin();pending.erase(pending.begin());
        if(!done.insert(name).second)continue;
        auto& sc=scripts.at(name);
        Tree body("Script",{Tree(name),sc.params,sc.goal,sc.record.tag.empty()?Tree("Template"):sc.record,Tree(to_string(sc.premises))});
        for(auto& l:sc.lines){
            Tree line(l.citation?"Citation":"Line",{Tree(l.reason),l.goal,Tree("Actual",l.actual)});
            if(l.citation)pending.insert(l.reason);
            for(auto i:l.refs)line.args.emplace_back("Ref",vector<Tree>{Tree(to_string(i))});
            for(auto& v:l.given)line.args.emplace_back("Given",vector<Tree>{Tree(v.first),v.second});
            for(auto& c:l.contexts)line.args.emplace_back("Context",vector<Tree>{Tree(c.first),Tree("Args",c.second)});
            body.args.push_back(move(line));
        }
        code.args.push_back(move(body));
    }
    auto result=bundle(code);
    // A normal map can call an abbreviation at evaluation time (e.g. NN).
    set<string> used;
    vector<const Tree*> todo{&result};
    while(!todo.empty()){
        auto node=todo.back();todo.pop_back();
        if(macros.count(node->tag))used.insert(node->tag);
        for(auto& a:node->args)todo.push_back(&a);
    }
    for(auto& name:used){
        auto& m=macros.at(name);
        result.args.edit()[1].args.emplace_back("Abbreviation",vector<Tree>{Tree(name),m.params,m.body});
    }
    return result;
}

// Compile a closed constructor fold to ordinary match cases.
map<pair<string,string>,string> folds;
void foldMap(Parser& p,const string& group,const string& source,const string& target){
    auto local=p.name(),key=group+"."+local;
    require(!syntaxEncodings.count(key)&&local.find('.')==string::npos&&!functions.count(key)&&!templateFolds.count(key)&&!plans.count(key)&&
            !signature.count(key)&&!macros.count(key),"duplicate or invalid fold "+key);
    Tree outer;
    if(p.peek()=="("){
        outer=p.params();
        require(!outer.args.empty(),"empty fold parameters");
    }
    p.expect(":");auto input=p.reference();p.expect("->");auto result=p.reference();
    require(systems.count(source),"fold requires a source system");
    auto src=langOf(source),dst=langOf(target);
    require(sorts.count(input)&&sorts.at(input)==src&&inLanguage(result,dst),"invalid fold endpoint sort");
    bool templated=!outer.args.empty();
    auto external=parameters(outer,dst);
    TemplateFold form{input,result,outer,{}};
    require(templated||!folds.count({group,input}),"ambiguous fold for "+input);
    require(!openNames.count(input),"open fold sort "+input);
    for(auto& n:names)require(n.second!=input,"identifier fold sort "+input);
    for(auto& n:series)require(n.second!=input,"indexed fold sort "+input);
    for(auto& f:families)require(f.second.result!=input,"open fold sort "+input);
    for(auto& a:supers)require(!a.second.count(input),"included fold sort "+input);
    set<string> missing;
    for(auto& a:signature)if(a.second.first==input)missing.insert(a.first);
    require(!missing.empty(),"empty fold sort "+input);
    Tree def("Function",{Tree(key),Tree("Params",{Tree("$value",{Tree(input)})}),Tree(result),Tree("$value")});
    p.expect("{");
    while(!p.take("}")){
        p.ops=localOps.count(src)?localOps.at(src):ops;
        auto pat=p.expr();
        if(localOps.count(src)&&pat.tag.find('.')==string::npos)pat.tag=src+"."+pat.tag;
        require(missing.erase(pat.tag),"unexpected or duplicate fold case "+pat.tag);
        require(!repeated.count(pat.tag),"fold requires fixed constructor arity");
        auto& fields=signature.at(pat.tag).second;
        require(fields.size()==pat.args.size(),"fold pattern arity "+pat.tag);
        Env calls;Types vars=external;
        for(size_t i=0;i<fields.size();++i){
            auto& arg=pat.args[i];auto& type=fields[i];
            require(arg.args.empty()&&arg.tag[0]=='$'&&!vars.count(arg.tag),"expected distinct fold variables");
            if(type=="nat"){vars[arg.tag]=type;continue;}
            auto prior=folds.find({group,type});
            require(type==input||prior!=folds.end(),"missing earlier fold for "+type);
            auto callee=type==input?key:prior->second;
            vars[arg.tag]=type==input?result:functions.at(callee).args[2].tag;
            calls[arg.tag]=Tree(callee,{arg});
        }
        p.expect("=>");
        p.ops=localOps.count(dst)?localOps.at(dst):ops;
        auto body=object(p,dst,vars,target,result);
        require(accepts(sortOf(body,vars),result),"fold result sort "+key);
        if(templated){
            Tree slots=outer;
            for(auto& arg:pat.args)slots.args.emplace_back(arg.tag,vector<Tree>{Tree(vars.at(arg.tag))});
            bool binds=false;
            inspectTemplate(body,{},binds);
            form.branches.emplace(pat.tag,Macro{move(slots),move(body),binds,result});
        }else def.args.emplace_back("Case",vector<Tree>{move(pat),replace_vars(move(body),calls)});
        p.expect(";");
    }
    p.ops=ops;
    if(!missing.empty())throw runtime_error("missing fold case "+*missing.begin());
    if(templated){
        templateFolds.emplace(key,move(form));
        return;
    }
    folds[{group,input}]=key;
    functions.emplace(key,move(def));
}
