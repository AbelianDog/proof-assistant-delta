// A schema stores checked syntax. Only a successful concrete replay supplies evidence.
struct Line {
    string at,reason;
    Tree goal;
    vector<size_t> refs;
    vector<Tree> actual;
    Env given;
    bool citation=false;
};
struct Script {
    string system;
    Tree params,goal,record;
    vector<Line> lines;
};
map<string,Script> scripts;
const Tree& ruleOf(const string& s,const string& name)const{
    for(auto& r:systems.at(s).args)
        if(r.tag=="Rule"&&r.args.size()>=5&&r.args[0].tag==name)return r;
    throw runtime_error("unknown rule "+name);
}
size_t number(Parser& p){
    auto n=p.peek();
    require(!n.empty()&&isdigit((unsigned char)n[0]),"expected line number");
    ++p.pos;return stoul(n);
}
Tree replay(const Script& script,const Env& args){
    Frame frame(depth);tick();
    auto& s=script.system;
    vector<Tree> records,goals;
    for(auto& line:script.lines){
        try{
            auto goal=replace_vars(line.goal,args);
            Tree record;
            if(line.citation){
                auto& src=scripts.at(line.reason);
                if(src.params.args.empty())record=src.record;
                else{
                    Env bindings;
                    for(size_t i=0;i<line.actual.size();++i){
                        auto& v=src.params.args[i];
                        auto actual=replace_vars(line.actual[i],args);
                        typed(actual,v.args[0].tag);bindings[v.tag]=move(actual);
                    }
                    record=replay(src,bindings);
                }
                if(s!=src.system){
                    require(parent.count(s)&&parent.at(s)==src.system,"not a direct parent proof");
                    retag(record,Tree(s));
                }
            }else{
                auto& r=ruleOf(s,line.reason).args;
                Env bindings;
                for(auto& v:line.given)bindings[v.first]=replace_vars(v.second,args);
                require(match(r[4],goal,bindings,sigils),"conclusion mismatch "+line.reason);
                Tree from("From"),actual("Args");
                for(size_t i=0;i<line.refs.size();++i){
                    auto index=line.refs[i];
                    require(match(r[2].args[i],goals[index],bindings,sigils),"premise mismatch "+line.reason);
                    from.args.push_back(records[index]);
                }
                for(auto& v:r[1].args){
                    require(bindings.count(v.tag),"missing parameter: use with "+v.tag);
                    actual.args.push_back(bindings.at(v.tag));
                }
                record=Tree("Step",{Tree(s),Tree(line.reason),move(actual),move(from)});
            }
            require(check(s,record)==goal,"line goal mismatch");
            records.push_back(move(record));goals.push_back(move(goal));
        }catch(const runtime_error& e){throw runtime_error(line.at+" "+e.what());}
    }
    require(goals.back()==replace_vars(script.goal,args),"final goal mismatch");
    return move(records.back());
}
void proofDef(Parser& p){
    bool schema=p.take("schema");
    auto name=p.name();Script script;
    if(schema){
        script.params=p.params();
        require(!script.params.args.empty(),"empty proof schema");
    }
    p.expect("in");auto s=p.name(),l=langOf(s),key=s+"."+name;
    require(name.find('.')==string::npos&&!scripts.count(key),"duplicate or invalid proof "+key);
    script.system=s;
    auto vars=parameters(script.params,l);
    if(localOps.count(l))p.ops=localOps.at(l);
    p.expect(":");script.goal=object(p,l,vars);validateDomain(s,script.goal,vars);
    p.expect("{");
    while(!p.take("}")){
        Line line;line.at=p.location();
        require(number(p)==script.lines.size()+1,"expected consecutive proof lines");
        p.expect(".");line.goal=object(p,l,vars);validateDomain(s,line.goal,vars);
        p.expect("by");line.citation=p.take("proof");
        if(!line.citation)p.take("rule");
        line.reason=p.name();
        if(line.citation){
            require(scripts.count(line.reason),"unknown qualified proof "+line.reason);
            auto& src=scripts.at(line.reason);
            require(src.system==s||(parent.count(s)&&parent.at(s)==src.system),"not a direct parent proof");
            if(p.peek()=="(")line.actual=p.list([&]{return object(p,l,vars);});
            require(src.params.args.size()==line.actual.size(),"proof arity");
        }else{
            auto& r=ruleOf(s,line.reason).args;
            if(p.take("from"))do{
                auto n=number(p);
                require(n>0&&n<=script.lines.size(),"expected earlier line");
                line.refs.push_back(n-1);
            }while(p.take(","));
            require(line.refs.size()==r[2].args.size(),"wrong premise count");
            if(p.take("with"))do{
                auto v=p.metaName();p.expect(":");p.expect("=");
                bool found=false;
                for(auto& param:r[1].args)found|=param.tag==v;
                require(found&&line.given.emplace(v,object(p,l,vars)).second,"invalid explicit parameter "+v);
            }while(p.take(","));
        }
        p.expect(";");script.lines.push_back(move(line));
    }
    require(!script.lines.empty(),"empty proof");
    p.ops=ops;
    if(!schema){
        script.record=replay(script,{});
        cout<<"PASS "<<key<<" = "<<script.goal<<"\n";
    }
    scripts.emplace(key,move(script));
}
Tree observe(const Tree& t){
    if(t.args.empty()&&expressions.count(t.tag))return expressions.at(t.tag);
    if(t.args.empty()&&scripts.count(t.tag)){
        auto& proof=scripts.at(t.tag);
        require(proof.params.args.empty(),"instantiate schema first");
        return proof.goal;
    }
    if(t.tag=="system_code"||t.tag=="reify"||t.tag=="endpoints")return eval(t,{});
    require(functions.count(t.tag),"expected expression, proof or translation "+t.tag);
    auto& params=functions.at(t.tag).args[1].args;
    require(params.size()==t.args.size(),"translation arity");
    Env env;
    Tree call(t.tag);
    for(size_t i=0;i<t.args.size();++i){
        auto& a=t.args[i];
        auto key="#arg"+to_string(i);
        if(params[i].args[0].tag=="Proof"){
            require(a.args.empty()&&scripts.count(a.tag),"expected qualified proof");
            auto& proof=scripts.at(a.tag);
            require(proof.params.args.empty(),"instantiate schema first");
            auto group=t.tag.substr(0,t.tag.rfind('.'));
            require(endpoints.count(group)&&endpoints.at(group).args[0].tag==proof.system,"wrong translation source");
            env[key]=proof.record;
        }else env[key]=observe(a);
        call.args.emplace_back(key);
    }
    return eval(call,env);
}
