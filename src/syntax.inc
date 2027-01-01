// The builtin uses the ordinary grammar, signature and system checker.
// It has no inference rules. Forests are balanced to avoid a depth cost
// proportional to the number of declarations in a system.
void installSyntax(){
    Parser p;
    p.module="Delta";
    p.accessible=[](const string&){return true;};
    istringstream words(R"(
        language Tree {
            sort Node ; sort Forest ;
            ctor Empty ( ) : Forest ;
            ctor Single ( Node ) : Forest ;
            ctor Join ( Forest , Forest ) : Forest ;
            ctor Name ( nat , nat ) : Node ;
            ctor Literal ( nat ) : Node ;
            ctor Apply ( nat , Forest ) : Node ;
            ctor Bind ( nat , Node , Node ) : Node ;
            ctor Raw ( nat , Forest ) : Node ;
            ctor Theory ( Node , Node ) : Node ;
            ctor Object ( nat , Node ) : Node ;
            ctor Evidence ( nat , Node ) : Node ;
            ctor CodeTree ( Node ) : Node ;
        }
        system Syntax using Tree { derive Tree.Node ; }
        <end>
    )");
    for(string token;words>>token;)p.tokens.emplace_back(token,1);
    load(p);
}

// Injective byte encoding. No hashes, numbering tables or allocation order.
Tree syntaxLabel(const string& s){
    string digits="1";
    for(unsigned char c:s)digits+=to_string(1000+c).substr(1);
    return Tree(move(digits));
}

enum class NodeKind { Name, Literal, Bind, Apply };
// A view of a checked object. Queries use the same classification as the
// materialized Delta.Tree.Node, retaining the original tag for decoding.
NodeKind nodeKind(const Tree& t)const{
    if(t.tag[0]=='@')return NodeKind::Name;
    if(numeral(t))return NodeKind::Literal;
    return binders.count(t.tag)?NodeKind::Bind:NodeKind::Apply;
}
Tree syntaxForest(const Tree& t,size_t lo,size_t hi,bool raw){
    Frame guard(depth);tick();
    if(lo==hi)return Tree("Delta.Tree.Empty");
    if(lo+1==hi)return {"Delta.Tree.Single",{syntaxNode(t.args[lo],raw)}};
    auto mid=lo+(hi-lo)/2;
    return {"Delta.Tree.Join",{syntaxForest(t,lo,mid,raw),syntaxForest(t,mid,hi,raw)}};
}
Tree syntaxNode(const Tree& t,bool raw){
    Frame guard(depth);tick();
    if(!raw)switch(nodeKind(t)){
        case NodeKind::Name:
            return {"Delta.Tree.Name",{syntaxLabel(category(t.tag.substr(1))),syntaxLabel(t.tag.substr(1))}};
        case NodeKind::Literal:return {"Delta.Tree.Literal",{t}};
        case NodeKind::Bind:
            if(t.args.size()!=2||!binding.at(t.tag).names.count(0))break;
            return {"Delta.Tree.Bind",{syntaxLabel(t.tag),syntaxNode(t.args[0],false),syntaxNode(t.args[1],false)}};
        case NodeKind::Apply:break;
    }
    return {raw?"Delta.Tree.Raw":"Delta.Tree.Apply",{syntaxLabel(t.tag),syntaxForest(t,0,t.args.size(),raw)}};
}
bool syntaxQuote(const string& h)const{
    return h=="Syntax.system"||h=="Syntax.quote"||h=="Syntax.proof"||h=="Syntax.code";
}
Tree syntaxObject(const string& s,const Tree& t){
    auto l=langOf(s);
    require(inLanguage(sortOf(t,{},l,l),l),"foreign syntax object");
    return {"Delta.Tree.Object",{syntaxLabel(s),syntaxNode(t,false)}};
}
Tree quoteSyntax(const Tree& call){
    auto& a=call.args;
    require(a.size()==(call.tag=="Syntax.quote"?2u:1u),call.tag+" arity");
    if(call.tag=="Syntax.code"){
        auto code=observe(a[0]);typed(code,"Code");
        return {"Delta.Tree.CodeTree",{syntaxNode(code,true)}};
    }
    auto& s=a[0].tag;
    require(a[0].args.empty(),"expected declaration name");
    if(call.tag=="Syntax.proof"){
        require(scripts.count(s)&&!scripts.at(s).record.tag.empty(),"expected concrete proof "+s);
        auto& script=scripts.at(s);
        return {"Delta.Tree.Evidence",{syntaxLabel(script.system),syntaxNode(script.record,true)}};
    }
    require(systems.count(s),"unknown syntax source "+s);
    auto l=langOf(s);
    if(call.tag=="Syntax.quote")return syntaxObject(s,observe(a[1]));
    Tree metadata("SyntaxV1");
    if(parent.count(s))metadata.args.emplace_back("Parent",vector<Tree>{Tree(parent.at(s))});
    set<string> languages{l};
    for(auto& item:systems.at(s).args)
        if(item.tag=="Rule"&&item.args.size()==6&&item.args[5].tag=="Preserve"){
            auto& source=item.args[5].args[0].tag;
            if(languages.insert(source).second)metadata.args.push_back(langs.at(source));
        }
    for(auto& b:binders)if(languages.count(owner.at(b)))metadata.args.push_back(binderMetadata(b));
    return {"Delta.Tree.Theory",{syntaxNode(bundle(systems.at(s)),true),syntaxNode(metadata,true)}};
}

bool syntaxOp(const string& h)const{
    return h=="Syntax.free"||h=="Syntax.fresh"||h=="Syntax.occurs"||
           h=="Syntax.freeFor"||h=="Syntax.subst"||h=="Syntax.instance"||h=="Syntax.alpha";
}

bool containsName(const Tree& t,const Tree& x,bool freeOnly){
    Frame guard(depth);tick();
    if(freeOnly&&nodeKind(t)==NodeKind::Bind){
        auto& b=binding.at(t.tag);
        bool shadow=false;
        for(auto i:b.names)if(t.args[i]==x)shadow=true;
        for(size_t i=0;i<t.args.size();++i)
            if(!b.names.count(i)&&!(shadow&&b.scopes.count(i))&&containsName(t.args[i],x,true))return true;
        return false;
    }
    if(t==x)return true;
    for(auto& c:t.args)if(containsName(c,x,freeOnly))return true;
    return false;
}

// Compare nearest binding depths. A free name only matches itself.
using Scope=vector<pair<string,string>>;
bool alphaEqual(const Tree& a,const Tree& b,Scope& scope){
    Frame guard(depth);tick();
    if(nodeKind(a)==NodeKind::Name){
        for(auto i=scope.rbegin();i!=scope.rend();++i){
            bool left=i->first==a.tag,right=i->second==b.tag;
            if(left||right)return left&&right;
        }
        return a==b;
    }
    if(a.tag!=b.tag||a.args.size()!=b.args.size())return false;
    if(nodeKind(a)==NodeKind::Bind){
        auto& slots=binding.at(a.tag);
        for(size_t i=0;i<a.args.size();++i)
            if(!slots.names.count(i)&&!slots.scopes.count(i)&&!alphaEqual(a.args[i],b.args[i],scope))return false;
        auto depthBefore=scope.size();
        for(auto i:slots.names){
            auto& x=a.args[i].tag;auto& y=b.args[i].tag;
            if(category(x.substr(1))!=category(y.substr(1)))return false;
            scope.emplace_back(x,y);
        }
        bool same=true;
        for(auto i:slots.scopes)if(!alphaEqual(a.args[i],b.args[i],scope)){same=false;break;}
        scope.resize(depthBefore);
        return same;
    }
    for(size_t i=0;i<a.args.size();++i)
        if(!alphaEqual(a.args[i],b.args[i],scope))return false;
    return true;
}

// Only the original children are visited. A conflicting binder matters
// exactly when we reach a free occurrence below it.
bool substituteName(Tree& p,const Tree& x,const Tree& t,const string& type,
                    const string& slot,bool conflict){
    Frame guard(depth);tick();
    if(p==x){
        if(conflict||!accepts(type,slot))return false;
        p=t;
        return true;
    }
    if(p.args.empty())return true;
    auto& params=signature.at(p.tag).second;
    if(nodeKind(p)==NodeKind::Bind){
        auto& b=binding.at(p.tag);
        bool shadow=false,inner=conflict;
        for(auto i:b.names){
            if(p.args[i]==x)shadow=true;
            inner=inner||containsName(t,p.args[i],true);
        }
        for(size_t i=0;i<p.args.size();++i){
            bool scoped=b.scopes.count(i);
            if(b.names.count(i)||(scoped&&shadow))continue;
            if(!substituteName(p.args.edit()[i],x,t,type,params[i],scoped?inner:conflict))return false;
        }
        return true;
    }
    for(size_t i=0;i<p.args.size();++i)
        if(!substituteName(p.args.edit()[i],x,t,type,params[i],conflict))return false;
    return true;
}

size_t syntaxArity(const string& h)const{
    return h=="Syntax.instance"?4u:(h=="Syntax.freeFor"||h=="Syntax.subst"?3u:2u);
}
Tree syntaxOperation(const string& h,const vector<Tree>& a){
    bool instance=h=="Syntax.instance",safe=h=="Syntax.freeFor",subst=h=="Syntax.subst";
    require(a.size()==syntaxArity(h),h+" arity");
    auto truth=[](bool b){return Tree(b?"true":"false");};
    vector<string> types;
    string lang;
    for(auto& v:a){
        auto ty=sortOf(v);
        require(sorts.count(ty),h+" expects object syntax");
        if(ty!="nat"){
            if(lang.empty())lang=sorts.at(ty);
            require(lang==sorts.at(ty),h+" mixes languages");
        }
        types.push_back(ty);
    }
    if(h=="Syntax.alpha"){
        Scope scope;
        return truth(alphaEqual(a[0],a[1],scope));
    }
    auto& x=a[instance||subst||safe?1:0];
    require(nodeKind(x)==NodeKind::Name,h+" expects a name");
    if(!instance&&!subst&&!safe){
        bool found=containsName(a[1],x,h!="Syntax.occurs");
        return truth(h=="Syntax.fresh"?!found:found);
    }
    size_t pi=safe?2:0,ti=safe?0:2;
    Tree result=a[pi];
    auto slot=types[pi];
    // A bare name may itself be a term via a category inclusion.
    if(result==x&&accepts(slot,types[ti]))slot=types[ti];
    bool ok=substituteName(result,x,a[ti],types[ti],slot,false);
    if(subst){
        require(ok,"illegal Syntax.subst: capture or incompatible position");
        typed(result,slot);
        return result;
    }
    return truth(ok&&(!instance||result==a[3]));
}
