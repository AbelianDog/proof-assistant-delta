// A schema stores checked syntax. Only a successful concrete replay supplies evidence.
struct Line {
    string at,reason;
    size_t transferStep=0;
    Tree goal;
    vector<size_t> refs;
    vector<Tree> actual;
    Env given;
    map<string,vector<Tree>> contexts;
    bool citation=false,reuse=false;
};
struct Script {
    string system;
    Tree params,goal,record;
    // Optional pre-expansion goal of a concrete, inferred prefix term.
    Tree origin;
    string originModule;
    vector<Line> lines;
    size_t premises=0;
};
map<string,Script> scripts;
const Tree& ruleOf(const string& s,const string& name)const{
    for(auto& r:systems.at(s).args)
        if(r.tag=="Rule"&&r.args.size()>=5&&r.args[0].tag==name)return r;
    throw runtime_error("unknown rule "+name);
}
// Explicitly qualified rules still replay as rules of the current system.
string proofReason(Parser& p,const string& system,bool& citation){
    bool legacy=p.peek()=="proof";
    bool explicitProof=p.takeProof(),explicitRule=!explicitProof&&p.take("rule");
    auto n=p.name();
    if(n.find('.')!=string::npos){
        n=p.checked(resolveMember(p.scope,p.checked(p.qualify(n)),false));
        auto dot=n.rfind('.');
        auto label=n.substr(dot+1);
        if(!explicitProof&&n.substr(0,dot)==system&&(explicitRule||!scripts.count(n))){
            for(auto& r:systems.at(system).args)
                if(r.tag=="Rule"&&r.args[0].tag==label){
                    citation=false;
                    return label;
                }
        }
        require(!explicitRule,"foreign rule "+n);
        citation=true;
        return n;
    }
    require(!legacy,"unknown qualified proof "+n);
    auto key=system+"."+n;
    if(!explicitRule){
        auto local=p.scope.prefix+"."+key;
        if(!p.scope.prefix.empty()&&scripts.count(local))key=local;
        else if(!scripts.count(key)){
            string candidate;
            for(auto& space:p.scope.opened){
                auto other=space+"."+key;
                if(!scripts.count(other)&&systems.count(space))other=space+"."+n;
                if(!scripts.count(other)||!visible(other))continue;
                require(candidate.empty()||candidate==other,"ambiguous proof "+n);
                candidate=other;
            }
            if(!candidate.empty())key=candidate;
        }
    }
    citation=!explicitRule&&(explicitProof||scripts.count(key));
    if(citation){
        if(!explicitProof)for(auto& rule:systems.at(system).args)
            require(rule.tag!="Rule"||rule.args[0].tag!=n,"ambiguous proof or rule "+n);
        return p.checked(key);
    }
    return n;
}
size_t number(Parser& p){
    auto n=p.peek();
    require(!n.empty()&&isdigit((unsigned char)n[0]),"expected line number");
    ++p.pos;return stoul(n);
}
// Build a candidate argument from two concrete trees. The ordinary rule
// checker still decides whether the resulting instance is admissible.
Tree contextOf(const Tree& u,const Tree& v,const Tree& a,const Tree& b,const Tree& hole){
    Frame frame(depth);tick();
    if(u==v)return u;
    if(u==a&&v==b)return hole;
    require(u.tag==v.tag&&u.args.size()==v.args.size(),"unexplained context difference");
    Tree out(u.tag);
    for(size_t i=0;i<u.args.size();++i)
        out.args.push_back(contextOf(u.args[i],v.args[i],a,b,hole));
    return out;
}
Env argumentsOf(const Line& line,const Env& args){
    Env bindings;
    for(auto& v:line.given)bindings[v.first]=replace_vars(v.second,args);
    for(auto& entry:line.contexts){
        auto xs=entry.second;
        for(auto& x:xs)x=replace_vars(move(x),args);
        bindings[entry.first]=contextOf(xs[0],xs[1],xs[2],xs[3],xs[4]);
    }
    return bindings;
}
// A line may use the same premise twice. Charge the expanded steps before
// copying, even on a branch that will not occur in the final derivation.
void chargeProof(const Tree& proof){
    Frame frame(depth);tick();
    for(auto& sub:proof.args.at(3).args)chargeProof(sub);
}
// A checked prefix belongs to one script, one substitution and one search.
// Only append completed lines; the caller discards a rejected suffix.
struct CheckedLines {
    vector<Tree> records,goals;
    void truncate(size_t n){records.resize(n);goals.resize(n);}
};
// Session-local preview only. A finished theorem always replays independently.
struct StepCache {
    string key;
    CheckedLines checked;
    vector<pair<size_t,size_t>> ends; // original token offset, expanded length
    size_t reused=0;
    void trim(size_t count){
        ends.resize(count);
        checked.truncate(count?ends.back().second:0);
    }
};
StepCache* stepCache=nullptr;
size_t insertedTokens=0;
ostream* progressStream=nullptr;
void extendChecked(CheckedLines& checked,const Script& script,const Env& args,
                   const vector<const Tree*>& supplied,const string& target){
    Frame frame(depth);tick();
    const auto& s=target.empty()?script.system:target;
    require(supplied.size()==script.premises,"wrong schema premise count");
    auto& records=checked.records;
    auto& goals=checked.goals;
    // Supplied premises live in the caller throughout this synchronous replay.
    auto evidenceAt=[&](size_t i)->const Tree&{
        return i<supplied.size()?*supplied[i]:records.at(i);
    };
    for(size_t i=records.size();i<script.lines.size();++i){
        auto& line=script.lines[i];
        try{
            auto goal=replace_vars(line.goal,args);
            Tree record;
            if(records.size()<script.premises){
                // Caller matched this instantiated premise against an earlier checked line.
                // Keep only the line number until a primitive step needs a copy.
            }else if(line.reuse){
                auto ref=line.refs.at(0);
                require(goals.at(ref)==goal,"copied premise mismatch");
                chargeProof(evidenceAt(ref));
                record=evidenceAt(ref);
            }else if(line.citation){
                auto& src=scripts.at(line.reason);
                if(src.params.args.empty()){
                    require(src.goal==goal,"line goal mismatch");
                    chargeProof(src.record);
                    record=src.record;
                }else{
                    auto bindings=argumentsOf(line,args);
                    for(size_t i=0;i<line.actual.size();++i){
                        auto& v=src.params.args[i];
                        auto actual=replace_vars(line.actual[i],args);
                        bindings[v.tag]=move(actual);
                    }
                    vector<const Tree*> evidence;
                    if(src.premises){
                        require(match(src.goal,goal,bindings),"schema conclusion mismatch "+line.reason);
                        for(size_t i=0;i<src.premises;++i){
                            auto index=line.refs[i];
                            require(match(src.lines[i].goal,goals[index],bindings),
                                    "schema premise mismatch "+line.reason);
                            evidence.push_back(&evidenceAt(index));
                        }
                    }
                    for(auto& v:src.params.args){
                        require(bindings.count(v.tag),"cannot infer schema parameter "+v.tag);
                        typed(bindings.at(v.tag),v.args[0].tag);
                    }
                    require(replace_vars(src.goal,bindings)==goal,"line goal mismatch");
                    record=replay(src,bindings,evidence,src.premises?s:src.system);
                }
                if(s!=src.system&&!src.premises){
                    retag(record,Tree(s));
                    require(check(s,record)==goal,"line goal mismatch");
                }
            }else{
                auto& r=ruleOf(s,line.reason).args;
                auto bindings=argumentsOf(line,args);
                require(match(r[4],goal,bindings),"conclusion mismatch "+line.reason);
                Tree from("From"),actual("Args");
                vector<const Tree*> known;
                for(size_t i=0;i<line.refs.size();++i){
                    auto index=line.refs[i];
                    require(match(r[2].args[i],goals[index],bindings),"premise mismatch "+line.reason);
                    chargeProof(evidenceAt(index));
                    from.args.push_back(evidenceAt(index));
                    known.push_back(&goals[index]);
                }
                for(auto& v:r[1].args){
                    require(bindings.count(v.tag),"missing parameter: use with "+v.tag);
                    actual.args.push_back(bindings.at(v.tag));
                }
                record=Tree("Step",{Tree(s),Tree(line.reason),move(actual),move(from)});
                require(checkStep(s,record,&known)==goal,"line goal mismatch");
            }

            records.push_back(move(record));goals.push_back(move(goal));
        }catch(const ConditionRejected& e){
            if(line.transferStep){
                auto pos=line.at.rfind(':');
                int row=stoi(line.at.substr(pos+1));
                string message="transfer step "+to_string(line.transferStep)+" ("+line.reason+
                    ", "+e.what()+")\n"+s+" |- "+surface(line.goal,s);
                throw OpenGoals{line.at.substr(0,pos),"Incomplete: "+line.at+": "+message,{{row,message}}};
            }
            throw ConditionRejected(line.at+" "+e.what());
        }catch(const runtime_error& e){
            throw runtime_error(line.at+" "+e.what());
        }
    }
}
Tree replay(const Script& script,const Env& args,const vector<const Tree*>& supplied={},
            const string& target=""){
    CheckedLines checked;
    extendChecked(checked,script,args,supplied,target);
    auto& records=checked.records;
    require(checked.goals.back()==replace_vars(script.goal,args),"final goal mismatch");
    if(records.size()==supplied.size()){
        chargeProof(*supplied.back());
        return *supplied.back();
    }
    return move(records.back());
}
// Elaborate R(1,S(2)) into ordinary lines. Only written lines get numbers.
size_t premiseRef(Parser& p,Script& script,const vector<size_t>& written,const Types& vars){
    Frame guard(depth);
    if(isdigit((unsigned char)p.peek()[0])){
        auto n=number(p);
        require(n>0&&n<=written.size(),"expected earlier line");
        return written[n-1];
    }
    Line line;line.at=p.location();line.reason=p.name();
    auto& r=ruleOf(script.system,line.reason).args;
    line.refs=p.list([&]{return premiseRef(p,script,written,vars);});
    require(line.refs.size()==r[2].args.size(),"wrong premise count");
    Env bindings;
    for(size_t i=0;i<line.refs.size();++i)
        require(match(r[2].args[i],script.lines[line.refs[i]].goal,bindings),
                "premise mismatch "+line.reason);
    for(auto& param:r[1].args)
        require(bindings.count(param.tag),"write a separate line for "+line.reason+": cannot infer "+param.tag);
    line.goal=replace_vars(r[4],bindings);
    p.checkHeight(line.goal);
    validateDomain(script.system,line.goal,vars);
    script.lines.push_back(move(line));
    return script.lines.size()-1;
}
void lineBindings(Parser& p,Line& line,const Tree& params,const string& l,const Types& vars,const string& s){
    if(p.take("with"))do{
        auto v=p.metaName();
        string wanted;
        for(auto& param:params.args)if(param.tag==v)wanted=param.args[0].tag;
        bool found=!wanted.empty();
        require(found&&!line.given.count(v)&&!line.contexts.count(v),"invalid explicit parameter "+v);
        if(p.take("via")){
            p.expect("context");
            auto xs=p.list([&]{return inlineObject(p,l,vars,{},s);});
            require(xs.size()==5,"context expects five arguments");
            line.contexts.emplace(v,move(xs));
        }else{
            p.expect(":");p.expect("=");
            line.given.emplace(v,inlineObject(p,l,vars,wanted,s));
        }
    }while(p.take(","));
}
#include "terms.inc"
#include "unfold.inc"
#include "search.inc"
#include "transfer.inc"
bool trackProofs=false;
bool endsSteps=false;
// A sequence after := continues only while the next statement has a by
// delimiter. Never look across a declaration body or another assignment.
static bool startsStep(const vector<pair<string,int>>& tokens,size_t pos){
    for(++pos;pos<tokens.size();++pos){
        const auto& t=tokens[pos].first;
        if(t=="by")return true;
        if(t==";"||t=="{"||t=="}"||t=="<end>"||
           (t==":"&&pos+1<tokens.size()&&tokens[pos+1].first=="="))return false;
    }
    return false;
}
map<int,string> verifiedLines;
bool smallPreview(const Tree& tree,size_t& remaining)const{
    if(auto q=sourceView(tree)){
        if(q->system.size()+4>remaining)return false;
        remaining-=q->system.size()+4;
        if(!smallPreview(q->source,remaining))return false;
        for(auto& a:q->actual)if(!smallPreview(a,remaining))return false;
        return true;
    }
    if(remaining<tree.tag.size()+1)return false;
    remaining-=tree.tag.size()+1;
    for(auto& child:tree.args)if(!smallPreview(child,remaining))return false;
    return true;
}
void rememberLine(const string& system,int line,const string& label,const Tree& goal){
    size_t remaining=1500;
    if(verifiedLines.size()<2000)
        verifiedLines[line]=label+" : "+(smallPreview(goal,remaining)?surface(goal,system):"...");
}
// Only the last node of each group is referenceable from source.
void appendSteps(string& view,const Script& script,const vector<size_t>& written,int end,
                 const vector<int>& rows={},size_t reused=0)const{
    view+="\n#steps "+to_string(end);
    if(!rows.empty()){
        view+="\n#cursor "+to_string(reused);
        for(int row:rows)view+=" "+to_string(row);
    }
    size_t begin=0;
    for(size_t i=0;i<written.size();++i){
        for(size_t j=begin;j<=written[i];++j){
            if(view.size()>65536){view+="\n...";return;}
            size_t budget=1500;
            const auto& goal=script.lines[j].goal;
            view+="\n"+to_string(i+1);
            if(j!=written[i])view+="."+to_string(j-begin+1);
            view+="  "+(smallPreview(goal,budget)?surface(goal,script.system):"...");
        }
        begin=written[i]+1;
    }
}
void proofDef(Parser& p){
    auto header=p.tokens.at(p.pos-1).second;
    bool schema=p.take("schema")||p.take("scheme");
    auto name=p.name();Script script;
    if(schema){
        script.params=p.params(true);
        require(!script.params.args.empty(),"empty proof schema");
    }
    p.expect("in");auto s=p.reference(),l=langOf(s),key=p.proofKey(s,name);
    require(name.find('.')==string::npos&&!scripts.count(key),"duplicate or invalid proof "+key);
    script.system=s;
    p.scope.language=l;
    for(auto& param:script.params.args.edit()){
        auto& ty=param.args.edit()[0].tag;
        ty=p.checked(resolveMember(p.scope,ty,true));
    }
    auto vars=parameters(script.params,l);
    if(localOps.count(l))p.ops=localOps.at(l);
    p.expect(":");
    Tree origin;
    bool inferred=p.take("=");
    if(!inferred){
        script.goal=inlineObject(p,l,vars,domains[s],s,schema?nullptr:&origin);
        validateDomain(s,script.goal,vars);
    }
    vector<size_t> written;
    bool assigned=!inferred&&p.take(":");
    if(assigned)p.expect("=");
    if(assigned)while(unfoldCommand(p,script,written)){}
    bool sequence=assigned&&startsStep(p.tokens,p.pos);
    vector<int> rows;
    int startRow=p.tokens.at(p.pos).second;
    auto finish=[&]{
        if(p.take(";")||p.peek()=="<end>"||p.peek()=="}")return;
        auto row=p.tokens.at(p.pos).second;
        require(row>p.tokens.at(p.pos-1).second&&p.indent.at(row)<=p.indent.at(startRow),"expected ;");
    };
    StepCache cold;
    auto& progress=stepCache?*stepCache:cold;
    bool interactive=!schema&&!workspace.empty()&&(sequence||(!assigned&&!inferred));
    if(interactive){
        if(progress.key!=key)progress=StepCache{};
        progress.key=key;
        progress.reused=0;
    }
    auto acceptStep=[&]{
        finish();
        size_t i=written.size();
        auto stop=make_pair(p.pos-insertedTokens,script.lines.size());
        if(interactive){
            if(i<progress.ends.size()&&progress.ends[i]==stop)++progress.reused;
            else{
                progress.trim(i);
                extendChecked(progress.checked,script,{},{},"");
                progress.ends.push_back(stop);
            }
        }
        written.push_back(script.lines.size()-1);
        rows.push_back(p.tokens.at(p.pos-1).second);
        if(interactive&&progressStream){
            size_t budget=2048;
            auto preview=[&](const Tree& t){return smallPreview(t,budget)?surface(t,s):string("...");};
            auto title=key+" : "+preview(script.goal);
            auto fact=to_string(i+1)+"  "+preview(script.lines.back().goal);
            *progressStream<<"step "<<header<<" "<<rows.back()<<" "<<i<<" "
                           <<title.size()<<" "<<fact.size()<<"\n"<<title<<fact<<flush;
        }
    };
    if(inferred){
        require(!schema,"transfer requires a concrete proof");
        p.expect("transfer");
        transferProof(p,script);
        finish();
    }else if(assigned&&!sequence){
        if(!runStrategy(p,script,written,script.goal,key))proofTerm(p,script,vars,written,script.goal,&origin);
        finish();
    }else{
        if(!sequence)p.expect("{");
        try{
            for(;;){
                while(unfoldCommand(p,script,written)){}
                if(sequence?!startsStep(p.tokens,p.pos):p.take("}"))break;
                startRow=p.tokens.at(p.pos).second;
                if(!schema&&(p.peek()=="<end>"||p.peek()=="?")){
                    TermState state;
                    state.pending.push_back({p.tokens.at(p.pos).second,script.goal,{}});
                    showGoals(p,script,written,script.lines.size(),state);
                }
                Line line;line.at=p.location();
                if(!sequence&&isdigit((unsigned char)p.peek()[0])&&p.tokens.at(p.pos+1).first=="."){
                    require(number(p)==written.size()+1,"expected consecutive proof lines");
                    p.expect(".");
                }
                if(schema&&p.peek()=="premise"&&!p.ops.count("premise")){
                    ++p.pos;
                    require(script.lines.size()==script.premises,"schema premises must come first");
                    line.goal=inlineObject(p,l,vars,domains[s],s);validateDomain(s,line.goal,vars);
                    script.lines.push_back(move(line));++script.premises;
                    acceptStep();
                    continue;
                }
                line.goal=inlineObject(p,l,vars,domains[s],s);validateDomain(s,line.goal,vars);
                p.expect("by");
                bool solved=runStrategy(p,script,written,line.goal,key);
                bool from=sequence&&!solved&&p.pos+1<p.tokens.size()&&p.tokens[p.pos+1].first=="from";
                if((sequence&&!from)||solved||p.peek()=="("||p.peek()=="?"||p.peek()=="<end>"){
                    if(!solved)proofTerm(p,script,vars,written,line.goal);
                    if(sequence)script.lines.back().at=line.at;
                    acceptStep();
                    continue;
                }
                line.reason=proofReason(p,s,line.citation);
                if(line.citation){
                    require(scripts.count(line.reason),"unknown qualified proof "+line.reason);
                    auto& src=scripts.at(line.reason);
                    requireProofSource(s,src.system);
                    bool explicitArgs=p.peek()=="(";
                    if(explicitArgs){
                        size_t index=0;
                        line.actual=p.list([&]{
                            require(index<src.params.args.size(),"proof arity");
                            return inlineObject(p,l,vars,src.params.args[index++].args[0].tag,s);
                        });
                    }
                    if(explicitArgs||!src.premises)
                        require(src.params.args.size()==line.actual.size(),"proof arity");
                    if(src.premises){
                        if(p.take("from"))do{
                            line.refs.push_back(premiseRef(p,script,written,vars));
                        }while(p.take(","));
                        require(line.refs.size()==src.premises,"wrong schema premise count");
                        if(!explicitArgs)lineBindings(p,line,src.params,l,vars,s);
                    }
                }else{
                    auto& r=ruleOf(s,line.reason).args;
                    if(p.take("from"))do{
                        line.refs.push_back(premiseRef(p,script,written,vars));
                    }while(p.take(","));
                    require(line.refs.size()==r[2].args.size(),"wrong premise count");
                    lineBindings(p,line,r[1],l,vars,s);
                }
                script.lines.push_back(move(line));
                acceptStep();
            }
            if(!schema&&sequence&&!(script.lines.back().goal==script.goal)){
                require(p.peek()=="<end>","final goal mismatch");
                TermState state;
                state.pending.push_back({p.tokens.at(p.pos).second,script.goal,{}});
                showGoals(p,script,written,script.lines.size(),state);
            }
        }catch(...){
            if(interactive)progress.trim(written.size());
            if(trackProofs&&!written.empty()){
                rememberLine(s,header,key,script.goal);
                if(verifiedLines.count(header))
                    appendSteps(verifiedLines.at(header),script,written,p.tokens.at(p.pos).second,rows,progress.reused);
            }
            throw;
        }
    }
    endsSteps=sequence;
    require(!script.lines.empty(),"empty proof");
    p.ops=ops;
    if(!schema){
        checkingProof=true;
        script.record=replay(script,{});
        require(check(s,script.record)==script.goal,"final proof mismatch");
        checkingProof=false;
        checkedSteps.clear();
        groundSorts.clear();
        if(trackProofs){
            for(size_t i=0;i<written.size();++i){
                auto& step=script.lines.at(written[i]);
                if(step.at.rfind(p.file+":",0)!=0)continue;
                auto row=stoi(step.at.substr(p.file.size()+1));
                rememberLine(s,row,key+" #"+to_string(i+1)+" by "+step.reason,step.goal);
            }
            rememberLine(s,header,key,script.goal);
            if(verifiedLines.count(header)){
                if(written.empty())written.push_back(script.lines.size()-1);
                appendSteps(verifiedLines.at(header),script,written,p.tokens.at(p.pos-1).second,rows,
                            interactive?progress.reused:0);
            }
        }
        cout<<"PASS "<<key;
        if(!brief)cout<<" = "<<script.goal;
        cout<<"\n";
    }
    scripts.emplace(key,move(script));
}
Tree observe(const Tree& t,vector<Tree>* inputs=nullptr,Tree* trace=nullptr){
    if(numeral(t))return t;
    if(t.args.empty()&&expressions.count(t.tag))return expressions.at(t.tag);
    if(t.args.empty()&&scripts.count(t.tag)){
        auto& proof=scripts.at(t.tag);
        require(proof.params.args.empty(),"instantiate schema first");
        return proof.goal;
    }
    if(syntaxQuote(t.tag))return quoteSyntax(t);
    if(syntaxOp(t.tag)){
        vector<Tree> args;
        for(auto& child:t.args)args.push_back(observe(child));
        return syntaxOperation(t.tag,args);
    }
    if(t.tag=="entry"||t.tag=="program")return programReference(t);
    if(syntaxEncodings.count(t.tag)){
        require(t.args.size()==1,"encoding expects one program");
        return encodeChecked(representations.at(t.tag),programReference(t.args[0]));
    }
    if(t.tag=="execution"){
        require(t.args.size()==1,"execution expects a map call");
        return execution(t.args[0]);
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
        }else if(numeral(a)){
            auto group=inlineGroup(t.tag);
            Tree value=a;
            if(endpoints.count(group))
                expandNumbers(value,endpoints.at(group).args[0].tag,params[i].args[0].tag);
            env[key]=move(value);
        }else env[key]=observe(a);
        if(inputs)inputs->push_back(params[i].args[0].tag=="Proof"?scripts.at(a.tag).goal:env[key]);
        call.args.emplace_back(key);
    }
    return eval(call,env,trace);
}

// Print the declared notation, keeping nested operators explicitly grouped.
string surface(const Tree& t,const string& system,bool nested=false)const{
    if(auto q=sourceView(t)){
        string text=q->system;
        if(!q->source.tag.empty())text+="[["+surface(q->source,q->system)+"]]";
        if(!q->actual.empty()){
            text+="(";
            for(size_t i=0;i<q->actual.size();++i)text+=(i?", ":"")+surface(q->actual[i],system);
            text+=")";
        }
        return text;
    }
    // Recover arguments from the current tree, never from a stale spelling
    // saved before substitution. Fall back on renamed binders or lost slots.
    if(t.abbreviation && t.abbreviation<=displayNames.size()){
        const auto& name=displayNames[t.abbreviation-1];
        const auto& m=macros.at(name);
        Env values;
        if(match(m.body,t,values) && values.size()==m.params.args.size()){
            const auto& lang=sorts.at(m.result);
            const auto& table=localOps.count(lang)?localOps.at(lang):ops;
            for(const auto& [symbol,op]:table){
                if(op.ctor!=name)continue;
                auto arg=[&](size_t i,bool group){
                    return surface(values.at(m.params.args[i].tag),system,group);
                };
                string raw;
                if(op.kind=="binder")raw=symbol+" "+arg(0,false)+", "+arg(1,false);
                else if(op.kind=="prefix")raw=symbol+" "+arg(0,true);
                else if(op.kind=="postfix")raw=arg(0,true)+" "+symbol;
                else raw=arg(0,true)+" "+symbol+" "+arg(1,true);
                return nested?"("+raw+")":raw;
            }
            string text=name+"(";
            for(auto& param:m.params.args){
                if(text.back()!='(')text+=", ";
                text+=surface(values.at(param.tag),system);
            }
            return text+")";
        }
    }
    auto it=numerals.find(system);
    if(it!=numerals.end()){
        const auto& n=it->second;
        const Tree* node=&t;
        size_t count=0;
        while(node->tag==n.succ&&node->args.size()==1){
            ++count;
            node=&node->args[0];
        }
        if(node->tag==n.zero&&node->args.empty())return to_string(count);
    }
    auto mark=t.tag.find('#');
    if(mark!=string::npos&&segmented(t.tag.substr(0,mark))){
        auto value=t.tag.substr(0,mark)+"(";
        for(size_t i=0;i<t.args.size();++i)
            value+=(i?", ":"")+surface(t.args[i],system)+": "+signature.at(t.tag).second[i];
        return value+")";
    }
    if(t.args.empty())return t.tag[0]=='@'?t.tag.substr(1):t.tag;
    if(owner.count(t.tag)){
        auto& lang=owner.at(t.tag);
        auto& table=localOps.count(lang)?localOps.at(lang):ops;
        for(auto& entry:table){
            auto& op=entry.second;
            if(op.ctor==t.tag&&op.kind=="mixfix"){
                string out=entry.first;
                for(size_t i=0;i<t.args.size();++i){
                    out+=" "+surface(t.args[i],system,true);
                    if(!op.after[i].empty())out+=" "+op.after[i];
                }
                return nested?"("+out+")":out;
            }
            if(op.ctor!=t.tag||t.args.size()!=((op.kind=="prefix"||op.kind=="postfix")?1u:2u))continue;
            string value;
            if(op.kind=="binder")
                value=entry.first+(isalpha((unsigned char)entry.first[0])?" ":"")+surface(t.args[0],system)+", "+surface(t.args[1],system);
            else if(op.kind=="prefix")value=entry.first+" "+surface(t.args[0],system,true);
            else if(op.kind=="postfix")value=surface(t.args[0],system,true)+" "+entry.first;
            else value=surface(t.args[0],system,true)+" "+entry.first+" "+surface(t.args[1],system,true);
            return nested?"("+value+")":value;
        }
    }
    string value=t.tag+"(";
    for(size_t i=0;i<t.args.size();++i)value+=(i?", ":"")+surface(t.args[i],system);
    return value+")";
}
#include "translation.inc"
void translateBlock(Parser& p){
    auto group=p.reference();
    require(endpoints.count(group),"unknown translation "+group);
    auto& ends=endpoints.at(group).args;
    auto lang=langOf(ends[1].tag);
    p.expect("{");
    cout<<group<<" : "<<ends[0].tag<<" -> "<<ends[1].tag<<"\n";
    while(!p.take("}")){
        if(p.takeProof()){translatedProof(p,group);continue;}
        auto name=p.metaName();p.expect("=");
        require(!expressions.count(name)&&!exprTemplates.count(name),"duplicate expr "+name);
        auto mapName=p.name(),key=group+"."+mapName;
        if(syntaxEncodings.count(key)){
            p.expect("(");auto input=p.expr();p.expect(")");p.expect(";");
            auto& r=representations.at(key);
            auto result=encodeChecked(r,programReference(input));
            expressions.emplace(name,move(result));
            cout<<"  "<<mapName<<"  "<<input<<" → "<<name<<" : "<<r.type<<"\n";
            continue;
        }
        require(mapName.find('.')==string::npos&&functions.count(key),"unknown map "+key);
        auto& def=functions.at(key).args;
        auto& type=def[2].tag;
        require(inLanguage(type,lang),"translation target language mismatch");
        Tree call(key,p.list([&]{return p.expr();}));
        p.expect(";");
        vector<Tree> inputs;
        auto result=observe(call,&inputs);
        sortOf(result,{},lang,lang);
        typed(result,type);
        cout<<"  "<<mapName<<"  ";
        for(size_t i=0;i<inputs.size();++i){
            if(i)cout<<", ";
            if(def[1].args[i].args[0].tag=="Proof")cout<<call.args[i].tag<<" : ";
            if(def[1].args[i].args[0].tag=="Code")cout<<call.args[i];
            else cout<<surface(inputs[i],ends[0].tag);
        }
        cout<<" ↦ "<<surface(result,ends[1].tag)<<"    ["<<name<<" : "<<type<<"]\n";
        expressions.emplace(name,move(result));
    }
}
