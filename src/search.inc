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
vector<Choice> choices(Parser& p,const string& system,size_t earlier){
    if(p.take("using")){
        return p.list([&]()->Choice{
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
        });
    }
    vector<Choice> result;
    for(auto& r:systems.at(system).args)
        if(r.tag=="Rule")result.push_back({r.args[0].tag,r.args[0].tag,r.args[2].args.size()});
    for(size_t i=1;i<=earlier;++i)result.push_back({to_string(i),to_string(i),0});
    return result;
}
void searchTerm(Parser& p,Script& script,const vector<size_t>& written,const Tree& goal,const string& key){
    require(script.params.args.empty(),"auto requires a concrete proof");
    auto options=choices(p,script.system,written.size());
    if(options.empty())throw Limit{};
    const auto start=script.lines.size();
    // Reject a bad earlier line before trying alternatives.
    if(start){
        auto saved=script.goal;
        script.goal=script.lines.back().goal;
        replay(script,{});
        script.goal=move(saved);
    }
    vector<const Choice*> path;
    ostringstream header;
    header<<key<<" "<<written.size()+1<<" "<<goal<<" := ";
    string evidence,expected;
    auto attempt=[&](){
        Parser term;
        term.file=p.location();
        term.accessible=p.accessible;
        // Names have already been qualified and checked by choices().
        for(auto c:path){
            if(c->citation)term.tokens.emplace_back("proof",0);
            else if(!isdigit((unsigned char)c->name[0]))term.tokens.emplace_back("rule",0);
            term.tokens.emplace_back(c->name,0);
        }
        term.tokens.emplace_back("<end>",0);
        auto original=script.goal;
        try{
            if(path.size()==1&&isdigit((unsigned char)path[0]->name[0])){
                auto index=written.at(number(term)-1);
                require(script.lines.at(index).goal==goal,"witness line mismatch");
                auto copy=script.lines[index];
                script.lines.push_back(move(copy));
            }else proofTerm(term,script,{},written,goal);
            require(term.peek()=="<end>","trailing proof term");
            script.goal=goal;
            auto record=replay(script,{});
            if(!witnessPath.empty()){
                ostringstream serialized;
                serialized<<record;
                evidence=serialized.str();
                require(!verifyOnly||evidence==expected,"witness derivation mismatch");
            }
            script.goal=move(original);
            return true;
        }catch(const runtime_error&){
            script.goal=move(original);
            script.lines.resize(start);
            if(verifyOnly)throw;
            return false;
        }
    };
    constexpr size_t maxNodes=9;
    if(verifyOnly){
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
        // Enumerate ordered trees by total node count. Each node fills one
        // open position and contributes exactly its declared premise count.
        std::function<bool(size_t,size_t)> visit=[&](size_t left,size_t slots){
            tick();
            if(!slots)return left==0&&attempt();
            for(auto& c:options){
                tick();
                if(slots+c.arity>left)continue;
                path.push_back(&c);
                if(visit(left-1,slots-1+c.arity))return true;
                path.pop_back();
            }
            return false;
        };
        bool found=false;
        for(size_t n=1;n<=maxNodes&&!found;++n)found=visit(n,1);
        if(!found)throw Limit{};
    }
    ostringstream result;
    result<<header.str();
    for(size_t i=0;i<path.size();++i)result<<(i?" ":"")<<path[i]->token;
    if(!brief)cout<<(verifyOnly?"REPLAY ":"FOUND ")<<result.str()<<"\n";
    if(!witnessPath.empty()&&!verifyOnly)witnessOutput<<result.str()<<" | "<<evidence<<"\n";
}
