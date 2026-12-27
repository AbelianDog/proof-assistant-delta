// Load dependencies before elaborating a file. Paths identify files, while
// declared module names (never filesystem paths) identify mathematical objects.
map<string,string> loadedFiles,moduleFiles;
vector<string> loading;
vector<Parser> orderedFiles;
set<string> privateNames,imports;
string currentModule;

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
    auto canonical=filesystem::canonical(path,ec);
    require(!ec&&filesystem::is_regular_file(canonical),"cannot open "+path.string());
    auto file=canonical.string();
    if(loadedFiles.count(file))return loadedFiles.at(file);
    if(find(loading.begin(),loading.end(),file)!=loading.end()){
        string chain;
        for(auto& item:loading)chain+=item+" -> ";
        throw runtime_error("cyclic import "+chain+file);
    }
    if(loading.size()>=128)throw Limit{};
    loading.push_back(file);
    Parser p(file);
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
            auto dep=discover(canonical.parent_path()/raw.substr(1,raw.size()-2));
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
void loadModules(){
    for(auto& p:orderedFiles){
        currentModule=p.module;
        imports=p.direct;
        p.accessible=[this](const string& n){return visible(n);};
        p.namespaceRoot=[this](const string& n){return moduleFiles.count(n)!=0;};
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
