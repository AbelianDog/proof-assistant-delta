// Size-change graphs: a row is a caller argument, a column a callee
// argument. 0 = unknown, 1 = same tree, 2 = strict structural descent.
using Descent=vector<vector<int>>;
using Origins=map<string,vector<int>>;
size_t checkedFunctions=0;
Descent composeDescent(const Descent& a,const Descent& b,size_t width){
    Descent c(a.size(),vector<int>(width));
    for(size_t i=0;i<a.size();++i)for(size_t j=0;j<b.size();++j)if(a[i][j])
        for(size_t k=0;k<width;++k)if(b[j][k])
            c[i][k]=max(c[i][k],max(a[i][j],b[j][k]));
    return c;
}
void bindParts(const Tree& pat,const vector<int>& origin,Origins& local){
    if(pat.args.empty()&&pat.tag[0]=='$'){local[pat.tag]=origin;return;}
    auto below=origin;
    for(auto& v:below)if(v)v=2;
    for(auto& child:pat.args)bindParts(child,below,local);
}
void patternOrigins(const Tree& value,const Tree& pat,const Origins& params,Origins& local){
    if(value.args.empty()&&params.count(value.tag)){
        bindParts(pat,params.at(value.tag),local);
        return;
    }
    // Decompose a syntactic tuple only when evaluation preserves its fields.
    if(value.tag==pat.tag&&value.args.size()==pat.args.size()&&
       isupper((unsigned char)value.tag[0])&&!functions.count(value.tag)&&
       !macros.count(value.tag)&&!syntaxOp(value.tag)){
        for(size_t i=0;i<pat.args.size();++i)
            patternOrigins(value.args[i],pat.args[i],params,local);
    }else bindParts(pat,{},local);
}
// A one-argument helper that can return only a matched proper child
// preserves descent even though the call itself is not a pattern variable.
bool projectsChild(const Tree& call){
    if(call.args.size()!=1||!functions.count(call.tag))return false;
    auto& f=functions.at(call.tag).args;
    if(f[1].args.size()!=1||!f[3].args.empty()||f[3].tag!=f[1].args[0].tag)return false;
    for(size_t i=4;i<f.size();++i){
        auto& c=f[i].args;
        if(c[1].tag[0]!='$'||!c[1].args.empty()||!properPart(c[0],c[1]))return false;
    }
    return true;
}
bool rebuiltChild(const Tree& a){
    if(a.tag[0]=='$')return a.args.empty();
    if(!signature.count(a.tag))return false;
    for(auto& child:a.args)if(!rebuiltChild(child))return false;
    return true;
}
void validateRecursion(){
    if(checkedFunctions==functions.size())return;
    using Edge=pair<string,string>;
    map<Edge,set<Descent>> edges;
    map<string,set<string>> graph;
    auto arity=[&](const string& name){return functions.at(name).args[1].args.size();};
    for(auto& entry:functions){
        auto& name=entry.first;
        auto& f=entry.second.args;
        size_t n=arity(name);
        Origins params;
        for(size_t i=0;i<n;++i){
            vector<int> id(n);id[i]=1;
            params[f[1].args[i].tag]=move(id);
        }
        auto scan=[&](const Tree& body,const Origins& vars,const string& nonzero,const Tree& pattern){
            vector<const Tree*> work{&body};
            while(!work.empty()){
                auto& t=*work.back();work.pop_back();
                for(auto& a:t.args)work.push_back(&a);
                if(!functions.count(t.tag))continue;
                graph[name].insert(t.tag);
                auto m=arity(t.tag);
                Descent d(n,vector<int>(m));
                for(size_t j=0;j<min(m,t.args.size());++j){
                    auto& a=t.args[j];
                    bool digit=a.tag=="#dropDigit"&&a.args.size()==1&&a.args[0].tag==nonzero;
                    bool projection=projectsChild(a);
                    if(!a.args.empty()&&params.count(f[3].tag)&&f[3].args.empty()&&
                       rebuiltChild(a)&&properPart(pattern,a)){
                        auto& from=params.at(f[3].tag);
                        for(size_t i=0;i<n;++i)if(from[i])d[i][j]=2;
                        continue;
                    }
                    auto& v=(digit||projection)?a.args[0]:a;
                    if(!v.args.empty()||!vars.count(v.tag))continue;
                    auto& from=vars.at(v.tag);
                    for(size_t i=0;i<from.size();++i)d[i][j]=(digit||projection)&&from[i]?2:from[i];
                }
                edges[{name,t.tag}].insert(move(d));
            }
        };
        scan(f[3],params,"",Tree("_"));
        bool zeroHandled=false;
        for(size_t i=4;i<f.size();++i){
            auto& branch=f[i].args;
            Origins local=params;
            patternOrigins(f[3],branch[0],params,local);
            scan(branch[1],local,zeroHandled?f[3].tag:"",branch[0]);
            if(branch[0]==Tree("0")&&f[3].args.empty()&&params.count(f[3].tag))
                zeroHandled=true;
        }
    }
    // Close paths returning to the starting function. Every idempotent
    // cycle must have a strictly decreasing diagonal component.
    for(auto& entry:graph){
        auto& start=entry.first;
        map<string,set<Descent>> seen;
        vector<pair<string,Descent>> todo;
        for(auto& next:entry.second)for(auto& d:edges.at({start,next}))
            todo.emplace_back(next,d);
        while(!todo.empty()){
            auto item=move(todo.back());todo.pop_back();
            auto& at=item.first;auto& d=item.second;
            if(!seen[at].insert(d).second)continue;
            if(start==at){
                bool strict=false;
                for(size_t i=0;i<d.size();++i)strict|=d[i][i]==2;
                require(strict||composeDescent(d,d,d.size())!=d,
                        "non-structural recursion in "+start);
            }
            for(auto& next:graph[at])for(auto& step:edges.at({at,next})){
                tick();
                todo.emplace_back(next,composeDescent(d,step,arity(next)));
            }
        }
    }
    checkedFunctions=functions.size();
}
