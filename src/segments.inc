// Count paths through the finite signature, saturating at two. A repeated
// field either consumes one more argument or advances without consuming.
template<class Fits>
string specialize(const string& head,size_t n,Fits fits){
    const auto& fields=signature.at(head).second;
    const auto& stars=repeated.at(head);
    size_t cols=n+1;
    if(fields.size()+1>min(fuel,size_t(16000000))/cols)throw Limit{};
    fuel-=(fields.size()+1)*cols;
    vector<unsigned char> paths((fields.size()+1)*cols);
    auto at=[&](size_t i,size_t j)->unsigned char&{return paths[i*cols+j];};
    at(0,0)=1;
    for(size_t i=0;i<fields.size();++i){
        bool star=stars.count(i);
        for(size_t j=0;j<=n;++j){
            auto ways=at(i,j);
            if(!ways)continue;
            auto add=[&](unsigned char& v){v=min(2,int(v)+ways);};
            if(star)add(at(i+1,j));
            if(j<n&&fits(j,fields[i]))add(at(star?i:i+1,j+1));
        }
    }
    size_t i=fields.size(),j=n;
    require(at(i,j),"no matching parameter groups in "+head);
    require(at(i,j)==1,"ambiguous parameter groups in "+head+"; annotate arguments as value: Sort");
    vector<string> concrete(n);
    string key=head;
    vector<size_t> widths(fields.size());
    while(i||j){
        if(stars.count(i)&&j&&at(i,j-1)&&fits(j-1,fields[i])){
            concrete[--j]=fields[i];
            ++widths[i];
        }else{
            --i;
            if(!stars.count(i))concrete[--j]=fields[i];
        }
    }
    for(auto slot:stars)key+="#"+to_string(widths[slot]);
    // Internal tags cannot be written as identifiers. Keep the chosen
    // positions stable under schema instantiation and substitution.
    signature.try_emplace(key,signature.at(head).first,move(concrete));
    owner.emplace(key,owner.at(head));
    return key;
}

map<size_t,string> fieldHints(Tree& t){
    map<size_t,string> hints;
    for(size_t i=0;i<t.args.size();++i){
        if(t.args[i].tag.rfind("#field:",0)!=0)continue;
        hints[i]=t.args[i].tag.substr(7);
        Tree arg=t.args[i].args[0];
        t.args.edit()[i]=move(arg);
    }
    return hints;
}
void resolveFields(Tree& t,const map<string,string>& vars,const map<size_t,string>& hints){
    if(!hints.empty())require(signature.count(t.tag),"field annotation requires constructor");
    if(segmented(t.tag)){
        vector<string> types;
        for(auto& a:t.args)types.push_back(sortOf(a,vars));
        t.tag=specialize(t.tag,types.size(),[&](size_t i,const string& ty){
            return (!hints.count(i)||hints.at(i)==ty)&&accepts(types[i],ty);
        });
    }else for(auto& hint:hints)
        require(validArity(t.tag,t.args.size())&&fieldType(t.tag,t.args.size(),hint.first)==hint.second,
                "wrong argument annotation in "+t.tag);
}
