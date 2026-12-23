// Members of Runtime. This format describes compiled expression maps.
// Do not silently reuse V1 if the meaning or layout of an instruction changes.
Tree program(const string& entry){
    require(!plans.count(entry),"ProgramV1 does not support proof maps");
    require(functions.count(entry)&&entry.find('.')!=string::npos&&entry[0]!='#',
            "expected a qualified expression map");
    set<string> pending{entry},done,groups,systemsUsed,languages,abbreviations;
    auto addType=[&](const string& type){
        if(type=="Bool"||type=="nat"||type=="Ast"||type=="Code")return;
        require(sorts.count(type),"unsupported ProgramV1 type "+type);
        languages.insert(sorts.at(type));
    };
    auto addSystem=[&](const string& s){
        if(s=="DML.Syntax"||(sigils&&s=="Delta.Syntax")||!systemsUsed.insert(s).second)return;
        const auto& sys=systems.at(s);
        languages.insert(langOf(s));
        for(size_t i=2;i<sys.args.size();++i){
            tick();
            auto& item=sys.args[i];
            if(item.tag=="Condition")pending.insert(item.args[0].tag);
            if(item.tag=="Rule"){
                require(item.args.size()==5,"ProgramV1 does not support imported rules");
                for(auto& call:item.args[3].args)pending.insert(call.tag);
            }
        }
    };
    while(!pending.empty()){
        tick();
        auto key=*pending.begin();pending.erase(pending.begin());
        if(!done.insert(key).second)continue;
        require(functions.count(key),"missing ProgramV1 dependency "+key);
        if(key[0]!='#'){
            auto group=key.substr(0,key.rfind('.'));
            require(endpoints.count(group),"missing translation endpoints "+key);
            if(groups.insert(group).second)
                for(auto& end:endpoints.at(group).args)addSystem(end.tag);
        }
        auto& f=functions.at(key).args;
        for(auto& param:f[1].args)addType(param.args[0].tag);
        addType(f[2].tag);
        // Patterns are not calls. A literal in one can still name another language.
        vector<const Tree*> todo;
        for(size_t i=4;i<f.size();++i)todo.push_back(&f[i].args[0]);
        while(!todo.empty()){
            tick();
            auto& pat=*todo.back();todo.pop_back();
            if(signature.count(pat.tag))languages.insert(owner.at(pat.tag));
            if(pat.tag[0]=='@')addType(category(pat.tag.substr(1)));
            for(auto& a:pat.args)todo.push_back(&a);
        }
        todo.push_back(&f[3]);
        for(size_t i=4;i<f.size();++i)todo.push_back(&f[i].args[1]);
        while(!todo.empty()){
            tick();
            auto& t=*todo.back();todo.pop_back();
            auto& h=t.tag;
            if(functions.count(h))pending.insert(h);
            else if(macros.count(h)){
                auto& m=macros.at(h);
                abbreviations.insert(h);
                for(auto& param:m.params.args)addType(param.args[0].tag);
                addType(m.result);
            }else if(signature.count(h))languages.insert(owner.at(h));
            else if(t.args.empty()&&!category(h[0]=='@'?h.substr(1):h).empty())
                addType(category(h[0]=='@'?h.substr(1):h));
            else require(h[0]=='$'||numeral(t)||h=="Unit"||h=="true"||h=="false"||
                         h=="eq"||h=="#lastDigit"||h=="#dropDigit",
                         "unsupported ProgramV1 operation "+h);
            for(auto& a:t.args)todo.push_back(&a);
        }
    }
    Tree root("ProgramV1",{Tree(entry)}),deps("Dependencies");
    for(auto& g:groups)root.args.emplace_back("Translation",vector<Tree>{Tree(g),endpoints.at(g)});
    set<string> included;
    for(auto& s:systemsUsed){
        deps.args.push_back(systems.at(s));
        included.insert(langOf(s));
    }
    for(auto& l:languages)if(!included.count(l))deps.args.push_back(langs.at(l));
    for(auto& b:binders)if(languages.count(owner.at(b)))
        deps.args.emplace_back("Binder",vector<Tree>{Tree(b)});
    for(auto& name:abbreviations){
        auto& m=macros.at(name);
        deps.args.emplace_back("Abbreviation",vector<Tree>{Tree(name),m.params,Tree(m.result),m.body});
    }
    for(auto& key:done)deps.args.push_back(functions.at(key));
    return {"Code",{move(root),move(deps)}};
}

// A selection retains the original root, even when the selected function
// also has a smaller standalone dependency closure.
const Tree& programSnapshot(const string& name)const{
    auto it=snapshots.find(name);
    require(it!=snapshots.end()&&(it->second.first.tag=="program"||it->second.first.tag=="entry"),
            "expected program snapshot "+name);
    return it->second.second;
}
const Tree& entryDefinition(const Tree& package,const string& key){
    require(package.tag=="Code"&&package.args.size()==2&&package.args[0].tag=="ProgramV1"&&
            !package.args[0].args.empty()&&package.args[1].tag=="Dependencies","expected ProgramV1");
    require(!key.empty()&&key[0]!='#'&&key.find('.')!=string::npos,"expected qualified entry");
    for(auto& item:package.args[1].args){
        tick();
        if(item.tag=="Function"&&item.args.size()>=5&&item.args[0]==Tree(key))return item;
    }
    throw runtime_error("entry not in program snapshot "+key);
}
Tree selectEntry(const Tree& query,bool refresh){
    require(query.args.size()==2&&query.args[0].args.empty()&&query.args[1].args.empty(),
            "entry expects a program snapshot and qualified map");
    auto& name=query.args[0].tag;
    auto& saved=programSnapshot(name);
    require(saved.args[0].tag=="ProgramV1","entry requires original program snapshot");
    auto& key=query.args[1].tag;
    auto package=refresh?observe(snapshots.at(name).first):saved;
    entryDefinition(package,key);
    Tree selected("Code",{Tree("EntryV1",{Tree(key)})});
    selected.args.push_back(move(package));
    return selected;
}
Tree inspectProgram(const string& op,const vector<Tree>& args){
    require(args.size()==1&&args[0].tag=="Code"&&args[0].args.size()==2,op+" expects program");
    auto& root=args[0].args[0];
    bool selected=root.tag=="EntryV1";
    require((selected&&root.args.size()==1)||(!selected&&root.tag=="ProgramV1"&&!root.args.empty()),
            op+" expects program");
    auto& package=selected?args[0].args[1]:args[0];
    auto& key=root.args.front();
    auto& def=entryDefinition(package,key.tag);
    if(op=="packageOf")return package;
    if(op=="entryOf")return def.args[0];
    if(op=="definitionOf")return def;
    if(op=="parametersOf")return def.args[1];
    if(op=="resultOf")return def.args[2];
    if(op=="subjectOf")return def.args[3];
    require(op=="branchesOf","unknown program view");
    return Tree("Cases",vector<Tree>(def.args.begin()+4,def.args.end()));
}

// Prefix stream of ordered trees. Tags use a dictionary in first-use order.
// Zero introduces a new tag. Positive references are one-based.
void writeProgram(const Tree& t,map<string,size_t>& tags,string& out){
    Frame frame(depth);tick();
    auto number=[&](size_t n){
        while(n>=128){out.push_back(char(128|(n&127)));n>>=7;}
        out.push_back(char(n));
    };
    auto id=tags.emplace(t.tag,tags.size()+1);
    if(id.second){
        number(0);number(t.tag.size());out+=t.tag;
    }else number(id.first->second);
    number(t.args.size());
    for(auto& child:t.args)writeProgram(child,tags,out);
}

// Decode independently, checking each node against the original as we go.
// Never allocate or recurse on the strength of a length from the input.
void readProgram(const Tree& t,vector<string>& tags,set<string>& seen,const string& data,size_t& offset){
    Frame frame(depth);tick();
    auto number=[&](){
        size_t value=0;
        for(size_t shift=0;shift<sizeof(size_t)*8;shift+=7){
            require(offset<data.size(),"short program encoding");
            unsigned char byte=data[offset++];
            size_t part=byte&127;
            require(part<=(size_t(-1)>>shift),"program length overflow");
            value|=part<<shift;
            if(byte<128){
                require(!shift||part,"noncanonical program length");
                return value;
            }
        }
        throw runtime_error("program length overflow");
    };
    auto id=number();
    if(!id){
        auto n=number();
        require(n==t.tag.size()&&data.compare(offset,n,t.tag)==0&&seen.insert(t.tag).second,
                "program tag mismatch");
        offset+=n;tags.push_back(t.tag);
    }else require(id<=tags.size()&&tags[id-1]==t.tag,"program reference mismatch");
    require(number()==t.args.size(),"program arity mismatch");
    for(auto& child:t.args)readProgram(child,tags,seen,data,offset);
}

// A representation is a linear, binder-free context in the target grammar.
// The optional third argument of join receives a weight for the right block.
struct Representation {
    string system,type;
    Tree zero,one,join,unit,combine,wrap;
    // A structural view may give selected (label, arity) pairs native names.
    bool structural=false;
    Tree empty,more,node;
    map<pair<string,size_t>,string> direct;
    map<string,string> variadic;
};
map<string,Representation> representations;
using Holes=vector<const Tree*>;

bool unpack(const Tree& pattern,const Tree& t,Holes& holes){
    Frame frame(depth);tick();
    if(pattern.tag[0]=='#'){
        holes.at(pattern.tag[1]-'0')=&t;
        return true;
    }
    if(t.tag!=pattern.tag||t.args.size()!=pattern.args.size())return false;
    for(size_t i=0;i<t.args.size();++i)
        if(!unpack(pattern.args[i],t.args[i],holes))return false;
    return true;
}

Tree targetPattern(Parser& p,const Representation& r,const string& label,size_t count,bool* weighted=nullptr){
    p.expect(label);
    Types types;
    map<string,string> holes;
    if(count){
        auto args=p.list([&]{return p.metaName();});
        require(args.size()==count||(weighted&&args.size()==3),"wrong representation arity "+label);
        if(weighted)*weighted=args.size()==3;
        for(auto& arg:args){
            require(types.emplace(arg,r.type).second,"duplicate representation parameter");
            if(label=="node"&&holes.empty())types.at(arg)="nat";
            holes.emplace(arg,"#"+to_string(holes.size()));
        }
    }
    p.expect("=");
    auto body=p.expr();p.expect(";");
    auto lang=langOf(r.system);
    vector<Tree*> pending{&body};
    while(!pending.empty()){
        auto& t=*pending.back();pending.pop_back();
        if(types.count(t.tag)&&t.args.empty())continue;
        if(localOps.count(lang)&&t.tag.find('.')==string::npos&&!numeral(t))t.tag=lang+"."+t.tag;
        require(numeral(t)||(signature.count(t.tag)&&!binders.count(t.tag)),
                "expected binder-free constructor in representation "+label);
        for(auto& child:t.args)pending.push_back(&child);
    }
    require(accepts(sortOf(body,types,lang,lang),r.type),"wrong representation sort "+label);
    pending.push_back(&body);
    while(!pending.empty()){
        auto& t=*pending.back();pending.pop_back();
        if(types.count(t.tag)){
            require(holes.count(t.tag),"repeated representation parameter "+t.tag);
            auto name=t.tag;t.tag=holes.at(name);holes.erase(name);
        }
        for(auto& child:t.args)pending.push_back(&child);
    }
    require(holes.empty(),"unused representation parameter in "+label);
    return body;
}

void binaryPatterns(Parser& p,Representation& r){
    r.zero=targetPattern(p,r,"zero",0);
    r.one=targetPattern(p,r,"one",0);
    bool weighted=false;
    r.join=targetPattern(p,r,"join",2,&weighted);
    Holes holes(3);
    require(!(r.zero==r.one)&&!unpack(r.join,r.zero,holes)&&!unpack(r.join,r.one,holes),
            "ambiguous representation patterns");
    if(weighted){
        r.unit=targetPattern(p,r,"unit",0);
        r.combine=targetPattern(p,r,"combine",2);
    }
}

void structuralPatterns(Parser& p,Representation& r,const string& lang){
    r.structural=true;
    set<string> used;
    if(p.peek()=="empty"){
        r.empty=targetPattern(p,r,"empty",0);
        r.more=targetPattern(p,r,"more",2);
        Holes holes(2);
        require(!unpack(r.more,r.empty,holes),"ambiguous child list");
        if(p.peek()=="node"){
            r.node=targetPattern(p,r,"node",2);
            used.insert(r.node.tag);
        }else require(p.peek()=="case","expected node or structural cases");
    }
    while(p.take("case")){
        require(p.quoted(),"expected quoted program label");
        string label=p.peek().substr(1,p.peek().size()-2);++p.pos;
        bool list=p.take("(");
        if(list){p.expect("*");p.expect(")");}
        p.expect("=");auto ctor=p.name();p.expect(";");
        if(localOps.count(lang)&&ctor.find('.')==string::npos)ctor=lang+"."+ctor;
        require(signature.count(ctor)&&owner.at(ctor)==lang&&!binders.count(ctor),
                "expected local nonbinding constructor "+ctor);
        auto& sig=signature.at(ctor);
        require(accepts(sig.first,r.type),"wrong structural result sort "+ctor);
        // A direct constructor may require a narrower sort in one field.
        // sortOf checks the actual child after the entire term is assembled.
        require(used.insert(ctor).second,"ambiguous structural constructor "+ctor);
        if(list){
            require(!r.more.tag.empty()&&sig.second.size()==1,"expected child list and unary constructor");
            require(r.variadic.emplace(label,ctor).second,"duplicate list case "+label);
        }else require(r.direct.emplace(make_pair(label,sig.second.size()),ctor).second,
                      "duplicate structural case "+label);
    }
}

set<string> syntaxEncodings;
void representationDef(Parser& p,string group="",string target=""){
    auto name=p.name();
    if(!group.empty()){
        require(name.find('.')==string::npos,"expected local encoding name");
        name=group+"."+name;
        require(!functions.count(name)&&!plans.count(name)&&!signature.count(name)&&!macros.count(name),
                "duplicate encoding "+name);
        syntaxEncodings.insert(name);
    }
    require(!representations.count(name),"duplicate representation "+name);
    Representation r;
    if(group.empty()){p.expect("in");r.system=p.name();}
    else r.system=target;
    auto lang=langOf(r.system);
    p.expect(":");r.type=p.name();
    require(sorts.count(r.type)&&sorts.at(r.type)==lang,"foreign representation sort");
    p.expect("{");
    if(localOps.count(lang))p.ops=localOps.at(lang);
    if(p.peek()=="empty"||p.peek()=="case")structuralPatterns(p,r,lang);
    else binaryPatterns(p,r);
    if(p.peek()=="wrap")r.wrap=targetPattern(p,r,"wrap",1);
    p.expect("}");p.ops=ops;
    representations.emplace(name,move(r));
}

// Move each argument exactly once. No evaluator calls or object-language axioms.
// Track the height of the assembled term, not just the template recursion.
// Deeply nested contexts must not build a tree too deep even to destroy.
struct Packed { Tree term; int height=0; };
Packed fillPattern(const Tree& pattern,Packed* args){
    Frame frame(depth);tick();
    if(pattern.tag[0]=='#')return move(args[pattern.tag[1]-'0']);
    Packed result{Tree(pattern.tag)};
    for(auto& child:pattern.args){
        auto part=fillPattern(child,args);
        result.height=max(result.height,part.height+1);
        if(result.height>240)throw Limit{};
        result.term.args.push_back(move(part.term));
    }
    return result;
}
// Structural layouts do not use the binary stream or its tag dictionary.
// When a fallback is declared, 1 followed by three digits per byte is a
// canonical nat leaf even for leading zero bytes. No arithmetic is evaluated.
string labelDigits(const string& name){
    string result="1";
    for(unsigned char c:name){
        tick();
        result.push_back(char('0'+c/100));
        result.push_back(char('0'+c/10%10));
        result.push_back(char('0'+c%10));
    }
    return result;
}
Packed packStructure(const Representation& r,const Tree& t){
    Frame frame(depth);tick();
    auto it=r.direct.find({t.tag,t.args.size()});
    if(it!=r.direct.end()){
        Packed out{Tree(it->second)};
        for(auto& child:t.args){
            auto part=packStructure(r,child);
            out.height=max(out.height,part.height+1);
            if(out.height>240)throw Limit{};
            out.term.args.push_back(move(part.term));
        }
        return out;
    }
    auto group=r.variadic.find(t.tag);
    require(group!=r.variadic.end()||!r.node.tag.empty(),"missing structural case "+t.tag+"/"+to_string(t.args.size()));
    auto list=fillPattern(r.empty,nullptr);
    for(auto i=t.args.rbegin();i!=t.args.rend();++i){
        Packed args[]={packStructure(r,*i),move(list)};
        list=fillPattern(r.more,args);
    }
    if(group!=r.variadic.end()){
        if(list.height>=240)throw Limit{};
        Tree parent(group->second);
        parent.args.push_back(move(list.term));
        return {move(parent),list.height+1};
    }
    Packed args[]={{Tree(labelDigits(t.tag))},move(list)};
    return fillPattern(r.node,args);
}
void checkStructure(const Representation& r,const Tree& t,const Tree& actual){
    Frame frame(depth);tick();
    auto it=r.direct.find({t.tag,t.args.size()});
    if(it!=r.direct.end()){
        require(it->second==actual.tag&&actual.args.size()==t.args.size(),
                "structural constructor mismatch for "+t.tag);
        for(size_t i=0;i<t.args.size();++i)checkStructure(r,t.args[i],actual.args[i]);
        return;
    }
    Holes fields(2);
    auto group=r.variadic.find(t.tag);
    if(group!=r.variadic.end()){
        require(actual.tag==group->second&&actual.args.size()==1,"expected structural list for "+t.tag);
        fields[1]=&actual.args.front();
    }else{
        require(!r.node.tag.empty()&&unpack(r.node,actual,fields),"expected structural node for "+t.tag);
        auto& label=fields[0]->tag;
        require(numeral(*fields[0])&&label[0]=='1'&&label.size()==1+3*t.tag.size(),
                "structural label length mismatch for "+t.tag);
        size_t pos=1;
        for(unsigned char c:t.tag){
            tick();
            int value=0;
            for(int i=0;i<3;++i)value=10*value+label[pos++]-'0';
            require(value==c,"structural label mismatch for "+t.tag);
        }
    }
    auto tail=fields[1];
    for(auto& child:t.args){
        require(unpack(r.more,*tail,fields),"missing structural child of "+t.tag);
        checkStructure(r,child,*fields[0]);
        tail=fields[1];
    }
    require(unpack(r.empty,*tail,fields),"unexpected structural child of "+t.tag);
}

Packed blockWeight(const Representation& r,size_t width){
    Frame frame(depth);
    if(width==1)return fillPattern(r.unit,nullptr);
    Packed args[]={blockWeight(r,width/2),blockWeight(r,width-width/2)};
    return fillPattern(r.combine,args);
}
// A short right block limits repeated copies of the weight in ordinary trees.
static size_t rightWidth(size_t width){return max(size_t(1),width/8);}
Packed packBits(const Representation& r,const string& bytes,size_t start,size_t width){
    Frame frame(depth);
    if(width==1){
        bool one=start==0||(static_cast<unsigned char>(bytes[(start-1)/8])&(128>>((start-1)%8)));
        return fillPattern(one?r.one:r.zero,nullptr);
    }
    size_t right=rightWidth(width),left=width-right;
    Packed args[]={packBits(r,bytes,start,left),packBits(r,bytes,start+left,right),
                 r.unit.tag.empty()?Packed{}:blockWeight(r,right)};
    return fillPattern(r.join,args);
}
void checkWeight(const Representation& r,const Tree& t,size_t width){
    Frame frame(depth);
    Holes holes(2);
    if(width==1){
        require(unpack(r.unit,t,holes),"wrong representation unit");
        return;
    }
    require(unpack(r.combine,t,holes),"wrong representation weight");
    checkWeight(r,*holes[0],width/2);
    checkWeight(r,*holes[1],width-width/2);
}
size_t readBits(const Representation& r,const Tree& t,string& bytes,size_t offset){
    Frame frame(depth);tick();
    Holes holes(3);
    if(unpack(r.join,t,holes)){
        size_t left=readBits(r,*holes[0],bytes,offset);
        size_t right=readBits(r,*holes[1],bytes,offset+left);
        require(right==rightWidth(left+right),"noncanonical representation split");
        if(holes[2])checkWeight(r,*holes[2],right);
        return left+right;
    }
    bool one=unpack(r.one,t,holes);
    require(one||unpack(r.zero,t,holes),"invalid representation bit");
    if(!offset)require(one,"missing initial program bit");
    else{
        if((offset-1)%8==0)bytes.push_back(0);
        if(one)bytes.back()=char(static_cast<unsigned char>(bytes.back())|(128>>((offset-1)%8)));
    }
    return 1;
}
void checkEncoding(const Representation& r,const Tree& code,const Tree& term){
    auto lang=langOf(r.system);
    require(accepts(sortOf(term,{},lang,lang),r.type),"wrong internalization sort");
    Holes top{&term};
    if(!r.wrap.tag.empty())require(unpack(r.wrap,term,top),"wrong representation wrapper");
    if(r.structural)return checkStructure(r,code,*top[0]);
    string bytes;
    auto bits=readBits(r,*top[0],bytes,0);
    require(bits==1+bytes.size()*8,"incomplete program byte");
    size_t offset=0;vector<string> tags;set<string> seen;
    readProgram(code,tags,seen,bytes,offset);
    require(offset==bytes.size(),"trailing program bytes");
}
// Record only successful function applications. Children are the calls made
// while evaluating the scrutinee and selected RHS, in evaluation order.
void chargeValue(const Tree& t){
    Frame frame(depth);tick();
    for(auto& a:t.args)chargeValue(a);
}
void recordCall(Tree& trace,const string& name,vector<Tree> args,Tree subject,
                size_t branch,Tree children,const Tree& output){
    for(auto& value:args)chargeValue(value);
    chargeValue(subject);
    chargeValue(output);
    Tree call("Call");
    call.args.emplace_back(name);
    call.args.emplace_back("Args",move(args));
    call.args.push_back(move(subject));
    call.args.emplace_back(to_string(branch));
    children.tag="Calls";
    call.args.push_back(move(children));
    call.args.push_back(output);
    trace.args.push_back(move(call));
}
Tree execution(const Tree& call){
    Tree result("ExecutionV1");
    result.args.push_back(program(call.tag));
    for(auto& a:call.args)
        require(numeral(a)||(a.args.empty()&&expressions.count(a.tag)),
                "execution expects an expression variable or numeral");
    Tree trace;
    observe(call,nullptr,&trace);
    require(trace.args.size()==1,"expected one root call");
    result.args.push_back(move(trace.args.front()));
    return result;
}
Tree encodeChecked(const Representation& r,const Tree& code){
    Packed packed;
    if(r.structural)packed=packStructure(r,code);
    else{
        string bytes;map<string,size_t> tags;
        writeProgram(code,tags,bytes);
        packed=packBits(r,bytes,0,bytes.size()*8+1);
    }
    if(!r.wrap.tag.empty())packed=fillPattern(r.wrap,&packed);
    checkEncoding(r,code,packed.term);
    return move(packed.term);
}
void internalize(Parser& p,const string& name,bool verify){
    auto format=p.name();
    require(representations.count(format),"unknown representation "+format);
    const auto& r=representations.at(format);
    p.expect("(");auto entry=p.peek()=="$"?p.metaName():p.name();
    bool run=p.peek()=="(";
    Tree query(entry);
    if(run)query.args=p.list([&]{return p.expr();});
    p.expect(")");p.expect(";");
    auto code=run?execution(query):(entry[0]=='$'?programSnapshot(entry):program(entry));
    p.checkHeight(code);
    if(verify){
        require(expressions.count(name),"unknown encoded expression "+name);
        checkEncoding(r,code,expressions.at(name));
        cout<<"VERIFIED "<<name<<" = "<<format<<"("<<query;
        if(run&&query.args.empty())cout<<"()";
        cout<<")\n";
        return;
    }
    require(!expressions.count(name)&&!exprTemplates.count(name)&&!snapshots.count(name),"duplicate expr "+name);
    auto term=encodeChecked(r,code);
    expressions.emplace(name,move(term));
    cout<<"INTERNALIZED "<<query;
    if(run&&query.args.empty())cout<<"()";
    cout<<" in "<<r.system<<" ["<<name<<" : "<<r.type<<"]\n";
}
