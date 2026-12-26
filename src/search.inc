// Search is a producer of ordinary prefix terms. Only the original proof
// elaborator and replay decide if a candidate is usable.
struct Choice {
    string token,name;
    size_t arity;
    bool citation=false;
};
string witnessPath;
ifstream witnessInput;
ostringstream witnessOutput;
bool verifyOnly=false;
void witnessOption(const string& option){
    require(witnessPath.empty(),"choose one proof witness option");
    witnessPath=option.substr(option.find('=')+1);
    require(filesystem::path(witnessPath).extension()==".prf","expected .prf path");
    verifyOnly=option.rfind("--check-prf=",0)==0||
               (option.rfind("--prf=",0)==0&&filesystem::exists(witnessPath));
    if(verifyOnly){
        witnessInput.open(witnessPath);
        string header;
        require(bool(getline(witnessInput,header))&&header=="Delta.prf 1","invalid witness header");
    }else{
        require(!filesystem::exists(witnessPath),"witness already exists");
        witnessOutput<<"Delta.prf 1\n";
    }
}
void finishWitnesses(){
    if(witnessPath.empty())return;
    if(verifyOnly){
        string extra;
        require(!getline(witnessInput,extra)&&witnessInput.eof(),"unexpected witness data");
        return;
    }
    // Never overwrite an existing file, including one created during search.
    auto data=witnessOutput.str();
    auto out=fopen(witnessPath.c_str(),"wx");
    require(out!=nullptr,"cannot create witness "+witnessPath);
    auto n=fwrite(data.data(),1,data.size(),out);
    require(fclose(out)==0&&n==data.size(),"cannot write witness "+witnessPath);
}
bool autoRequest(Parser& p,const string& system){
    if(p.peek()!="auto")return false;
    // Existing rules named auto retain their old meaning.
    for(auto& r:systems.at(system).args)
        if(r.tag=="Rule"&&r.args[0].tag=="auto")return false;
    ++p.pos;
    return true;
}
Choice readChoice(Parser& p,const string& system,size_t earlier){
    if(isdigit((unsigned char)p.peek()[0])){
        auto n=number(p);
        require(n>0&&n<=earlier,"expected earlier line");
        return {to_string(n),to_string(n),0};
    }
    if(p.take("proof")){
        auto name=p.reference();
        require(scripts.count(name),"unknown qualified proof "+name);
        auto& src=scripts.at(name);
        require(src.system==system||(parent.count(system)&&parent.at(system)==src.system),
                "not a direct parent proof");
        return {"proof:"+name,name,src.premises,true};
    }
    p.take("rule");
    auto name=p.name();
    return {name,name,ruleOf(system,name).args[2].args.size()};
}
// A named list is expanded at the use site, never installed in the system.
struct RuleSet { string system; vector<Choice> entries; };
map<string,RuleSet> ruleSets;
vector<Choice> choiceList(Parser& p,const string& system,size_t earlier){
    vector<Choice> result;
    auto includeSet=[&](){
        auto name=p.reference();
        auto it=ruleSets.find(name);
        require(it!=ruleSets.end(),"unknown ruleset "+name);
        require(it->second.system==system,"wrong ruleset system "+name);
        for(auto& entry:it->second.entries){
            tick();
            result.push_back(entry);
        }
    };
    if(!p.take("(")){
        includeSet();
        return result;
    }
    if(!p.take(")")){
        do{
            // A rule literally named ruleset remains usable on its own.
            if(p.peek()=="ruleset"&&p.tokens.at(p.pos+1).first!=","&&
               p.tokens.at(p.pos+1).first!=")"){
                ++p.pos;
                includeSet();
            }else result.push_back(readChoice(p,system,earlier));
        }while(p.take(","));
        p.expect(")");
    }
    return result;
}
void ruleSetDef(Parser& p){
    auto name=p.declaration();
    require(!ruleSets.count(name),"duplicate ruleset "+name);
    p.expect("in");
    auto system=p.reference();
    require(systems.count(system),"unknown ruleset system "+system);
    p.expect("=");
    auto entries=choiceList(p,system,0);
    p.expect(";");
    require(!entries.empty(),"empty ruleset");
    // Keep the first occurrence so overlapping groups cannot grow exponentially.
    set<string> seen;
    vector<Choice> unique;
    for(auto& c:entries)if(seen.insert(c.token).second)unique.push_back(move(c));
    ruleSets.emplace(name,RuleSet{system,move(unique)});
}
vector<Choice> choices(Parser& p,const string& system,size_t earlier){
    if(p.take("using"))return choiceList(p,system,earlier);
    vector<Choice> result;
    for(auto& r:systems.at(system).args)
        if(r.tag=="Rule")result.push_back({r.args[0].tag,r.args[0].tag,r.args[2].args.size()});
    for(size_t i=1;i<=earlier;++i)result.push_back({to_string(i),to_string(i),0});
    return result;
}
// A fixed constructor clash survives every substitution. Keep variables
// unconstrained here; repeated occurrences are checked by full unification.
bool compatibleShape(const Tree& a,const Tree& b){
    Frame guard(depth);tick();
    if(a.tag.front()=='$'||b.tag.front()=='$')return true;
    if(a.tag!=b.tag||a.args.size()!=b.args.size())return false;
    for(size_t i=0;i<a.args.size();++i)
        if(!compatibleShape(a.args[i],b.args[i]))return false;
    return true;
}
bool tryPlan(Parser& p,Script& script,const vector<size_t>& written,const Tree& goal,const string& key,
             vector<Choice> options,bool exact=false,const string& branch=""){
    require(script.params.args.empty(),"auto requires a concrete proof");
    if(options.empty())return false;
    const auto start=script.lines.size();
    // Reject a bad earlier line before trying alternatives.
    CheckedLines prefix;
    if(start)extendChecked(prefix,script,{},{},{});
    vector<const Choice*> path;
    ostringstream header;
    header<<branch<<key<<" "<<written.size()+1<<" "<<goal<<" := ";
    string evidence,expected;
    auto attempt=[&](){
        Parser term;
        term.file=p.location();
        // A public group may contain a private lemma. Only resolved
        // citations from this candidate can occur in the synthetic term.
        term.accessible=[&](const string& n){
            return any_of(path.begin(),path.end(),[&](const Choice* c){
                return c->citation&&c->name==n;
            });
        };
        // Names have already been qualified and checked by choices().
        for(auto c:path){
            if(c->citation)term.tokens.emplace_back("proof",0);
            else if(!isdigit((unsigned char)c->name[0]))term.tokens.emplace_back("rule",0);
            term.tokens.emplace_back(c->name,0);
        }
        term.tokens.emplace_back("<end>",0);
        try{
            if(path.size()==1&&isdigit((unsigned char)path[0]->name[0])){
                auto index=written.at(number(term)-1);
                require(script.lines.at(index).goal==goal,"witness line mismatch");
                auto copy=script.lines[index];
                script.lines.push_back(move(copy));
            }else proofTerm(term,script,{},written,goal);
            require(term.peek()=="<end>","trailing proof term");
            extendChecked(prefix,script,{},{},{});
            require(prefix.goals.back()==goal,"search goal mismatch");
            const auto& record=prefix.records.back();
            if(!witnessPath.empty()){
                ostringstream serialized;
                serialized<<record;
                evidence=serialized.str();
                require(!verifyOnly||exact||evidence==expected,"witness derivation mismatch");
            }
            return true;
        }catch(const runtime_error&){
            prefix.truncate(start);
            script.lines.resize(start);
            if(verifyOnly)throw;
            return false;
        }
    };
    constexpr size_t maxNodes=9;
    if(exact){
        for(auto& c:options)path.push_back(&c);
        if(!attempt())return false;
    }else if(verifyOnly){
        string row;
        require(bool(getline(witnessInput,row))&&row.rfind(header.str(),0)==0,"witness target mismatch "+key);
        auto divider=row.find(" | ",header.str().size());
        require(divider!=string::npos,"missing witness derivation");
        expected=row.substr(divider+3);
        istringstream tokens(row.substr(header.str().size(),divider-header.str().size()));
        string token;
        size_t slots=1;
        while(tokens>>token){
            require(slots&&path.size()<maxNodes,"invalid witness length");
            auto it=find_if(options.begin(),options.end(),[&](const Choice& c){return c.token==token;});
            require(it!=options.end(),"disallowed witness step "+token);
            path.push_back(&*it);
            slots=slots-1+it->arity;
        }
        require(!slots,"incomplete witness");
        attempt();
    }else{
        // Freeze shapes before attempts can reallocate script.lines.
        struct Shape { Tree conclusion; vector<Tree> premises; };
        vector<Shape> shapes;
        for(auto& c:options){
            tick();
            if(c.citation){
                auto& src=scripts.at(c.name);
                shapes.push_back({src.goal,{}});
                for(size_t i=0;i<src.premises;++i)
                    shapes.back().premises.push_back(src.lines[i].goal);
            }else if(isdigit((unsigned char)c.name[0])){
                shapes.push_back({prefix.goals.at(written.at(stoul(c.name)-1)),{}});
            }else{
                auto& rule=ruleOf(script.system,c.name).args;
                shapes.push_back({rule[4],rule[2].args});
            }
        }
        vector<const Tree*> pending{&goal};
        std::function<bool(size_t)> visit=[&](size_t left){
            tick();
            if(pending.empty())return left==0&&attempt();
            auto wanted=pending.back();
            pending.pop_back();
            auto rest=pending.size();
            for(size_t i=0;i<options.size();++i){
                tick();
                auto slots=rest+options[i].arity;
                if(slots>=left||(!slots&&left!=1))continue;
                if(!compatibleShape(*wanted,shapes[i].conclusion))continue;
                auto& children=shapes[i].premises;
                for(auto it=children.rbegin();it!=children.rend();++it)pending.push_back(&*it);
                path.push_back(&options[i]);
                if(visit(left-1))return true;
                path.pop_back();
                pending.resize(rest);
            }
            pending.push_back(wanted);
            return false;
        };
        bool found=false;
        for(size_t n=1;n<=maxNodes&&!found;++n)found=visit(n);
        if(!found)return false;
    }
    ostringstream result;
    result<<header.str();
    for(size_t i=0;i<path.size();++i)result<<(i?" ":"")<<path[i]->token;
    if(exact&&verifyOnly){
        string row;
        require(bool(getline(witnessInput,row))&&row==result.str()+" | "+evidence,"tactic witness mismatch");
    }
    if(!brief)cout<<(verifyOnly?"REPLAY ":"FOUND ")<<result.str()<<"\n";
    if(!witnessPath.empty()&&!verifyOnly)witnessOutput<<result.str()<<" | "<<evidence<<"\n";
    return true;
}
#include "tactics.inc"
