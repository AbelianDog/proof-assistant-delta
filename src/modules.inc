// Load dependencies before elaborating a file. Paths identify files, while
// declared module names (never filesystem paths) identify mathematical objects.
map<string,string> loadedFiles,moduleFiles;
vector<string> loading;
vector<Parser> orderedFiles;
set<string> privateNames,imports;
string currentModule;
filesystem::path workspace;
map<filesystem::path,string> buffers;

// The editor starts us in the workspace. Only read local Delta sources.
filesystem::path editorPath(const filesystem::path& path){
    auto relative=path.lexically_normal().lexically_relative(workspace);
    require(!relative.empty()&&*relative.begin()!=".."&&relative.extension()==".delta",
            "expected a .delta file in the workspace");
    auto resolved=filesystem::weakly_canonical(workspace/relative);
    relative=resolved.lexically_relative(workspace);
    require(!relative.empty()&&*relative.begin()!=".."&&relative.extension()==".delta",
            "import outside workspace");
    return resolved;
}
void editorInput(istream& input){
    brief=true;
    workspace=filesystem::canonical(filesystem::current_path());
    // LF-delimited UTF-8 paths, then a byte count and exactly that many bytes.
    string entry,path,size;
    require(bool(getline(input,entry))&&!entry.empty(),"missing editor entry");
    size_t remaining=64*1024*1024;
    while(getline(input,path)){
        require(!path.empty()&&bool(getline(input,size))&&!size.empty()&&
                size.find_first_not_of("0123456789")==string::npos,"invalid editor buffer");
        auto n=stoull(size);
        require(n<=remaining,"editor input too large");
        remaining-=n;
        string source(n,'\0');
        require(bool(input.read(source.data(),n)),"truncated editor buffer");
        require(buffers.emplace(editorPath(filesystem::u8path(path)),move(source)).second,
                "duplicate editor buffer");
    }
    auto mainFile=editorPath(filesystem::u8path(entry));
    require(buffers.count(mainFile),"missing editor buffer");
    fuel=20000000000ULL;
    discover(mainFile);
}

bool visible(const string& name)const{
    auto dot=name.find('.');
    if(dot==string::npos)return true;
    auto root=name.substr(0,dot);
    if(root==currentModule||!moduleFiles.count(root))return true;
    if(!imports.count(root))return false;
    for(;;){
        dot=name.find('.',dot+1);
        if(privateNames.count(name.substr(0,dot)))return false;
        if(dot==string::npos)return true;
    }
}

string discover(const filesystem::path& path){
    error_code ec;
    auto canonical=workspace.empty()?filesystem::canonical(path,ec):editorPath(path);
    auto buffer=buffers.find(canonical);
    if(ec||(buffer==buffers.end()&&!filesystem::is_regular_file(canonical)))
        throw runtime_error("cannot open "+(workspace.empty()?path.string():path.u8string()));
    auto file=workspace.empty()?canonical.string():canonical.u8string();
    if(loadedFiles.count(file))return loadedFiles.at(file);
    if(find(loading.begin(),loading.end(),file)!=loading.end()){
        string chain;
        for(auto& item:loading)chain+=item+" -> ";
        throw runtime_error("cyclic import "+chain+file);
    }
    if(loading.size()>=128)throw Limit{};
    loading.push_back(file);
    Parser p;
    p.file=file;
    if(buffer!=buffers.end()){
        istringstream stream(buffer->second);
        p.tokenize(stream);
    }else{
        ifstream stream(canonical);
        require(bool(stream),"cannot open "+file);
        p.tokenize(stream);
    }
    try{
        if(p.take("module")){
            p.module=p.name();p.expect(";");
            require(isupper((unsigned char)p.module[0])&&p.module.find('.')==string::npos&&
                    p.module!="Delta","invalid module name "+p.module);
            require(!moduleFiles.count(p.module),"duplicate module "+p.module+" in "+file);
            moduleFiles.emplace(p.module,file);
        }
        while(p.take("import")){
            require(p.quoted(),"expected quoted import path");
            auto raw=p.peek();++p.pos;p.expect(";");
            require(raw.size()>2,"empty import path");
            auto name=raw.substr(1,raw.size()-2);
            auto dep=discover(canonical.parent_path()/(workspace.empty()?filesystem::path(name):filesystem::u8path(name)));
            if(!dep.empty())p.direct.insert(dep);
        }
        loading.pop_back();
        loadedFiles.emplace(file,p.module);
        orderedFiles.push_back(move(p));
        return loadedFiles.at(file);
    }catch(const runtime_error& e){
        throw runtime_error(p.location()+": "+e.what());
    }
}

// Resolve all file headers first. Even a deferred map body must not name a
// module supplied later on the command line without a direct import.
void enterModule(Parser& p){
        currentModule=p.module;
        imports=p.direct;
        p.accessible=[this](const string& n){return visible(n);};
        p.resolve=[this](const Parser::Scope& scope,const string& name,bool type){
            return resolveMember(scope,name,type);
        };
        p.resolveTerm=[this](const Parser::Scope& scope,const string& n){
            if(!scope.language.empty()&&macros.count(scope.language+"."+n))return scope.language+"."+n;
            string result;
            for(auto& space:scope.opened)if(macros.count(space+"."+n)&&visible(space+"."+n)){
                require(result.empty(),"ambiguous abbreviation "+n);
                result=space+"."+n;
            }
            return result.empty()?n:result;
        };
        p.namespaceRoot=[this](const string& n){return moduleFiles.count(n)!=0;};
}
void loadModules(){
    for(auto& p:orderedFiles){
        enterModule(p);
        try{
            if(p.module.empty())load(p);
            else{
                Env saved,origins;
                map<string,Macro> templates;
                expressions.swap(saved);
                expressionOrigins.swap(origins);
                exprTemplates.swap(templates);
                load(p);
                expressions.swap(saved);
                expressionOrigins.swap(origins);
                exprTemplates.swap(templates);
                privateNames.insert(p.hidden.begin(),p.hidden.end());
            }
        }catch(const runtime_error& e){
            throw runtime_error(p.location()+" near "+p.peek()+": "+e.what());
        }
        p.tokens.clear();
    }
}
