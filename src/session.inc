// A single editor worker handles one request at a time. Never retain
// streams, source overlays, or Parser callbacks capturing another Runtime.
struct EditorSession {
    using Tokens=vector<pair<string,int>>;
    struct Source {
        string file;
        set<string> direct;
        Tokens tokens;
        vector<int> indent;
        bool operator==(const Source& other)const{
            return file==other.file&&direct==other.direct&&tokens==other.tokens&&indent==other.indent;
        }
    };
    struct Point {
        size_t offset, count;
        Parser::Scope scope;
        set<string> locals, abbreviations, hidden;
        map<string,Parser::Op> ops;
        unique_ptr<const Runtime> environment;
    };
    vector<Source> dependencies;
    Tokens previous;
    vector<int> previousIndent;
    Runtime::StepCache steps;
    vector<Point> points;
    size_t reused=0,checked=0;
    map<int,string> lines;
    bool ready=false;

    void save(const Runtime& state,const Parser& p,size_t offset){
        require(state.orderedFiles.empty()&&state.buffers.empty()&&state.depth==0&&p.depth==0,
                "invalid editor checkpoint");
        if(points.size()>=4)points.erase(points.begin()+1);
        points.push_back({offset,reused+checked,p.scope,p.locals,p.abbreviations,p.hidden,p.ops,
                          make_unique<const Runtime>(state)});
    }

    void update(istream& input,ostream* progress=nullptr){
        ready=false;
        reused=checked=0;
        lines.clear();
        auto r=make_unique<Runtime>();
        r->sorts.emplace("nat","");
        r->editorInput(input);
        r->buffers.clear();
        Parser p=move(r->orderedFiles.back());
        r->orderedFiles.pop_back();
        // Resolution may change direct visibility even when all transitive
        // dependencies are still present in exactly the same order.
        vector<Source> next;
        for(auto& dep:r->orderedFiles)next.push_back({dep.file,dep.direct,dep.tokens,dep.indent});
        next.push_back({p.file,p.direct,Tokens(p.tokens.begin(),p.tokens.begin()+p.pos),{}});
        if(dependencies!=next){
            points.clear();
            steps={};
            dependencies=move(next);
        }
        // Compare original tokens, including line numbers. Extending a
        // language can insert inherited productions into the working parser.
        auto common=mismatch(previous.begin(),previous.end(),p.tokens.begin(),p.tokens.end());
        size_t same=common.first-previous.begin();
        for(size_t i=0;i<same;++i){
            auto row=p.tokens[i].second;
            if(previousIndent.at(row)!=p.indent.at(row)){same=i;break;}
        }
        previousIndent=p.indent;
        while(!steps.ends.empty()&&steps.ends.back().first>same)steps.trim(steps.ends.size()-1);
        previous=p.tokens;
        while(!points.empty()&&points.back().offset>same)points.pop_back();
        // A new token can continue the preceding unterminated proof term.
        if(!points.empty()&&same&&points.back().offset==same&&
           previous[same-1].first!=";"&&previous[same-1].first!="}")points.pop_back();
        if(!points.empty()&&points.back().environment->endsSteps&&
           Runtime::startsStep(previous,points.back().offset))points.pop_back();
        if(points.empty()){
            r->installSyntax();
            r->loadModules();
            r->orderedFiles.clear();
            r->enterModule(p);
            if(!p.module.empty()){
                r->expressions.clear();
                r->expressionOrigins.clear();
                r->exprTemplates.clear();
            }
            p.ops=r->ops;
            r->trackProofs=true;
            save(*r,p,p.pos);
        }else{
            auto& last=points.back();
            reused=last.count;
            r=make_unique<Runtime>(*last.environment);
            r->enterModule(p);
            p.pos=last.offset;
            p.scope=last.scope;
            p.locals=last.locals;
            p.abbreviations=last.abbreviations;
            p.hidden=last.hidden;
            p.ops=last.ops;
        }
        ready=true;
        try{
            while(p.peek()!="<end>"){
                r->endsSteps=false;
                r->progressStream=progress;
                r->stepCache=&steps;
                r->insertedTokens=p.tokens.size()-previous.size();
                r->load(p,true);
                r->progressStream=nullptr;
                r->stepCache=nullptr;
                ++checked;
                save(*r,p,p.pos-(p.tokens.size()-previous.size()));
            }
        }catch(const OpenGoals& draft){
            lines=r->verifiedLines;
            if(draft.file==p.file)for(auto& view:draft.views)lines[view.first]=view.second;
            throw;
        }catch(const runtime_error& e){
            lines=r->verifiedLines;
            throw runtime_error(p.location()+" near "+p.peek()+": "+e.what());
        }
        lines=r->verifiedLines;
    }
};

struct IgnoreOutput:streambuf {
    int_type overflow(int_type ch)override{return traits_type::not_eof(ch);}
    streamsize xsputn(const char*,streamsize n)override{return n;}
};

// Frame both directions by byte count. User print and PASS output must
// never become transport messages.
int editorSession(istream& input){
    EditorSession session;
    string size;
    while(getline(input,size)){
        bool grammar=!size.empty()&&size.front()=='g';
        if(grammar)size.erase(0,1);
        bool streaming=!size.empty()&&size.front()=='+';
        if(streaming)size.erase(0,1);
        if(size.empty()||size.find_first_not_of("0123456789")!=string::npos)return 1;
        auto n=stoull(size);
        if(n>72*1024*1024)return 1;
        string packet(n,'\0');
        if(!input.read(packet.data(),n))return 1;
        istringstream request(move(packet));
        IgnoreOutput sink;
        auto channel=cout.rdbuf(&sink);
        int status=0;
        string error;
        ostream frames(channel);
        try{session.update(request,streaming?&frames:nullptr);}
        catch(const OpenGoals& draft){status=2;error=draft.message;}
        catch(const Limit&){status=2;error="Incomplete: resource limit";}
        catch(const exception& e){status=1;error="Failed: "+string(e.what());}
        cout.rdbuf(channel);
        if(grammar&&session.ready&&!session.points.empty())
            session.lines[0]=session.points.back().environment->grammarJSON();
        cout<<status<<" "<<session.reused<<" "<<session.checked<<" "<<error.size()
            <<" "<<session.lines.size()<<"\n"<<error;
        for(auto& item:session.lines)
            cout<<item.first<<" "<<item.second.size()<<"\n"<<item.second;
        cout.flush();
    }
    return 0;
}
