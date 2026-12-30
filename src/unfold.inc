// Proof presentation only. A command never adds a line to the certificate.
struct UnfoldItem {
    string name;
    set<size_t> positions;
    bool except=false;
};
size_t unfoldView(Tree& t,const UnfoldItem& item,size_t& seen){
    Frame frame(depth);tick();
    auto q=sourceView(t);
    bool macro=t.abbreviation&&t.abbreviation<=displayNames.size();
    if(q||macro){
        const string& n=q?q->system:displayNames[t.abbreviation-1];
        if(n==item.name){
            ++seen;
            if(item.positions.empty()||item.positions.count(seen)!=item.except){
                t.abbreviation=q?q->image.abbreviation:macros.at(n).body.abbreviation;
                return 1;
            }
        }
        // Do not expose hidden implementation details of a folded object.
        if(q)return 0;
        const auto& body=macros.at(n).body;
        Env args;
        if(match(body,t,args)){
            // Visit each argument once, even if the expansion duplicates it.
            size_t changed=0;
            for(auto& param:macros.at(n).params.args){
                auto it=args.find(param.tag);
                if(it!=args.end())changed+=unfoldView(it->second,item,seen);
            }
            if(changed){
                auto replacement=replace_vars(body,args);
                if(replacement==t){
                    replacement.abbreviation=t.abbreviation;
                    t=move(replacement);
                    return changed;
                }
            }
            return 0;
        }
    }
    if(t.args.empty())return 0;
    size_t changed=0;
    for(auto& child:t.args.edit())changed+=unfoldView(child,item,seen);
    return changed;
}
size_t unfoldNumber(Parser& p){
    const auto& n=p.peek();
    require(n.size()<=9&&isdigit((unsigned char)n[0]),"expected unfold index");
    return number(p);
}
bool unfoldCommand(Parser& p,Script& script,const vector<size_t>& written){
    if(p.peek()!="unfold"||p.pos+1>=p.tokens.size()||
       (p.tokens[p.pos+1].first[0]!='"'&&!isalpha((unsigned char)p.tokens[p.pos+1].first[0]))||
       p.tokens[p.pos+1].first=="by")return false;
    auto row=p.tokens[p.pos++].second;
    bool dot=false;
    vector<UnfoldItem> items;
    do{
        string n;
        if(p.quoted()){
            auto token=p.peek();
            ++p.pos;
            auto op=p.ops.find(token.substr(1,token.size()-2));
            require(op!=p.ops.end()&&macros.count(op->second.ctor),"not an abbreviation notation "+token);
            n=p.checked(op->second.ctor);
        }else{
            n=p.name();
            dot=n.back()=='.';
            if(dot)n.pop_back();
            require(!n.empty(),"expected unfold name");
            n=p.checked(p.qualify(n));
        }
        require(macros.count(n)||systems.count(n),"unknown unfold name "+n);
        UnfoldItem item{n,{},false};
        if(!dot&&p.take("at")){
            item.except=p.take("-");
            do{
                auto index=unfoldNumber(p);
                require(index>0&&item.positions.insert(index).second,"invalid unfold occurrence");
            }while(isdigit((unsigned char)p.peek()[0]));
        }
        items.push_back(move(item));
    }while(!dot&&p.take(","));
    vector<Tree*> locations;
    bool all=false;
    if(!dot&&p.take("in")){
        all=p.take("*");
        if(all){
            for(auto i:written)locations.push_back(&script.lines[i].goal);
        }else if(p.peek()!="|"){
            do{
                auto i=unfoldNumber(p);
                require(i&&i<=written.size(),"unknown unfold premise");
                locations.push_back(&script.lines[written[i-1]].goal);
            }while(p.take(","));
        }
        if(p.take("|")){
            p.expect("-");
            if(p.take("*"))locations.push_back(&script.goal);
        }else if(all)locations.push_back(&script.goal);
    }else locations.push_back(&script.goal);
    require(dot||p.take(".")||p.take(";")||p.tokens.at(p.pos).second>row,
            "expected end of unfold command");
    for(auto& item:items){
        size_t total=0;
        for(auto* location:locations){
            size_t seen=0;
            auto changed=unfoldView(*location,item,seen);
            if(!item.positions.empty()&&seen)
                require(*item.positions.rbegin()<=seen,"invalid unfold occurrence");
            require(all||changed,"no occurrence of "+item.name);
            total+=changed;
        }
        require(total,"no occurrence of "+item.name);
    }
    return true;
}
