#pragma once
#include <memory>
#include <cstdio>
#include <algorithm>
#include <functional>
#include <iostream>
#include <fstream>
#include <filesystem>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <set>
#include <stdexcept>
#include <cctype>
using namespace std;

// Tree copies share their children. Reading always yields const references.
struct Tree;
class Children {
    using List=vector<Tree>;
    shared_ptr<List> data;
    const List& read()const;
public:
    Children()=default;
    Children(List items);
    operator const List&()const{return read();}
    size_t size()const{return read().size();}
    bool empty()const{return !data||read().empty();}
    auto begin()const{return read().begin();}
    auto end()const{return read().end();}
    auto rbegin()const{return read().rbegin();}
    auto rend()const{return read().rend();}
    const Tree& front()const{return read().front();}
    const Tree& back()const{return read().back();}
    const Tree& operator[](size_t i)const{return read()[i];}
    const Tree& at(size_t i)const{return read().at(i);}
    bool operator==(const Children& other)const;
    List& edit();
    void push_back(Tree item);
    template<class... Args> void emplace_back(Args&&... args){
        edit().emplace_back(std::forward<Args>(args)...);
    }
};
struct Tree {
    string tag;
    Children args;
    // Editor-only spelling hint. Equality and serialization ignore it.
    size_t abbreviation=0;
    Tree(string n="",vector<Tree> a={}):tag(move(n)),args(move(a)){}
    bool operator==(const Tree& b) const {return tag==b.tag && args==b.args;}
};
inline Children::Children(List items){
    if(!items.empty())data=make_shared<List>(move(items));
}
inline const vector<Tree>& Children::read()const{
    static const List none;
    return data?*data:none;
}
inline vector<Tree>& Children::edit(){
    if(!data)data=make_shared<List>();
    else if(!data.unique())data=make_shared<List>(*data);
    return *data;
}
inline void Children::push_back(Tree item){edit().push_back(move(item));}
inline bool Children::operator==(const Children& other)const{
    return data==other.data||read()==other.read();
}
ostream& operator<<(ostream& o,const Tree& t){
    o<<t.tag;
    if(!t.args.empty()){
        o<<"(";
        for(size_t i=0;i<t.args.size();++i)o<<(i?", ":"")<<t.args[i];
        o<<")";
    }
    return o;
}
void require(bool ok,string msg){if(!ok)throw runtime_error(msg);}
using Env=map<string,Tree>;
struct Limit{};
struct ConditionRejected : runtime_error { using runtime_error::runtime_error; };
// A draft is never evidence. Unwind out of elaboration before registration.
struct OpenGoals {
    string file,message;
    map<int,string> views;
};
struct Frame {
    int& depth;
    Frame(int& d):depth(d){if(++depth>256)throw Limit{};}
    ~Frame(){--depth;}
};
struct Parser{
    vector<pair<string,int>> tokens;
    vector<int> indent{0};
    size_t pos=0;
    int depth=0;
    string file;
    Parser()=default;
    void tokenize(istream& f){
        string line;int n=0;
        while(getline(f,line)){
            ++n;
            int column=0;
            for(char ch:line){
                if(ch==' ')++column;
                else if(ch=='\t')column+=4-column%4;
                else break;
            }
            indent.push_back(column);
            for(size_t i=0;i<line.size();){
                unsigned char c=line[i];
                if(isspace(c)){++i;continue;}
                if(line.substr(i,2)=="//")break;
                size_t j=i++;
                if(c=='"'){
                    auto end=line.find('"',i);
                    require(end!=string::npos,file+":"+to_string(n)+": unterminated symbol");
                    i=end+1;
                }else if(c>=128){
                    while(i<line.size()&&((unsigned char)line[i]&192)==128)++i;
                }else if(isdigit(c)){
                    while(i<line.size()&&isdigit((unsigned char)line[i]))++i;
                }else if(isalpha(c)||c=='_'){
                    while(i<line.size()&&(isalnum((unsigned char)line[i])||line[i]=='_'||line[i]=='.'))++i;
                }else if(line.substr(j,2)=="=>"||line.substr(j,2)=="->")++i;
                tokens.emplace_back(line.substr(j,i-j),n);
            }
        }
        tokens.emplace_back("<end>",n+1);
        indent.push_back(0);
    }
    string peek()const{return tokens.at(pos).first;}
    string location()const{return file+":"+to_string(tokens.at(pos).second);}
    static bool proofKeyword(const string& k){
        return k=="proof"||k=="theorem"||k=="lemma"||k=="proposition";
    }
    bool citation(){
        // Leave a qualified name for reference(), including its visibility checks.
        return takeProof()||peek().find('.')!=string::npos;
    }
    bool takeProof(){if(!proofKeyword(peek()))return false;++pos;return true;}
    bool take(string s){if(peek()!=s)return false;++pos;return true;}
    void expect(string s){require(take(s),"expected "+s);}
    string name(){
        string s=peek();require(isalpha((unsigned char)s[0])||s[0]=='_',"expected identifier");
        ++pos;return s;
    }
    // Local labels (e.g. rule names) use name(), global references use reference().
    string module;
    set<string> locals,abbreviations,hidden,direct;
    function<bool(const string&)> accessible,namespaceRoot;
    // Lexical namespace state belongs to this file, never to an imported file.
    struct Scope { string prefix,language; set<string> opened; } scope;
    function<string(const Scope&,const string&,bool)> resolve;
    function<string(const Scope&,const string&)> resolveTerm;
    bool restricted=false;
    string declaration(bool abbr=false){
        auto n=name();
        require(n.find('.')==string::npos,"expected unqualified declaration "+n);
        if(!scope.prefix.empty()){
            auto full=scope.prefix+"."+n;
            if(restricted)hidden.insert(full);
            return full;
        }
        if(module.empty()){
            require(!namespaceRoot(n),"declaration conflicts with module "+n);
            return n;
        }
        require(!direct.count(n),"declaration shadows imported module "+n);
        require(n!=module&&locals.insert(n).second,"duplicate module member "+n);
        if(abbr)abbreviations.insert(n);
        auto full=module+"."+n;
        if(restricted)hidden.insert(full);
        return full;
    }
    string qualify(const string& n)const{
        return locals.count(n.substr(0,n.find('.')))?module+"."+n:n;
    }
    string checked(string n)const{
        require(accessible(n),"private or unimported name "+n);
        return n;
    }
    string reference(bool type=false){
        auto n=qualify(name());
        checked(n);
        return checked(resolve?resolve(scope,n,type):n);
    }
    string termName(){
        auto n=name();
        if(n.find('.')!=string::npos||abbreviations.count(n))return checked(qualify(n));
        return resolveTerm?checked(resolveTerm(scope,n)):n;
    }
    string proofKey(const string& sys,const string& n){
        auto key=sys+"."+n;
        const auto& space=scope.prefix.empty()?module:scope.prefix;
        if(!space.empty()&&sys!=space&&sys.rfind(space+".",0)!=0)key=space+"."+key;
        if(restricted)hidden.insert(key);
        return key;
    }
    template<class F> auto list(F f){
        vector<decltype(f())> v;expect("(");
        if(!take(")")){
            do{v.push_back(f());}while(take(","));
            expect(")");
        }
        return v;
    }
    struct Op { string ctor,kind; int power; vector<string> after{}; };
    map<string,Op> ops;
    function<const map<string,Op>*(const string&,bool)> sourceOps;
    bool quoted()const{return peek()[0]=='"';}
    static bool operatorWord(const string& token){
        return !token.empty()&&isalpha((unsigned char)token[0])&&
            token.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")==string::npos;
    }
    static bool unicodeMark(const string& token){
        if(token.empty())return false;
        auto c=(unsigned char)token[0];
        return c>=192&&token.size()==(c<224?2u:c<240?3u:4u);
    }
    static string fixity(string k){
        return k=="infix"?"non":k=="infixl"?"left":k=="infixr"?"right":k;
    }
    Op production(const string& left,vector<string>& args,string& symbol,map<string,size_t>& slots){
        require(quoted(),"expected quoted operator");
        string q=peek();++pos;
        symbol=q.substr(1,q.size()-2);
        require(!symbol.empty()&&!ops.count(symbol),"duplicate or empty operator "+symbol);
        bool mark=operatorWord(symbol)||unicodeMark(symbol);
        for(auto& item:ops)for(auto& sep:item.second.after)
            require(symbol!=sep||symbol=="[","operator conflicts with separator "+symbol);
        // A quoted separator after the first hole selects a mixfix production.
        auto separator=pos+(peek()=="("?6:1);
        if(left.empty()&&separator<tokens.size()&&tokens.at(separator).first.front()=='"'){
            require(mark||symbol=="["||symbol=="|","invalid mixfix opener");
            vector<string> after;
            do{
                if(take("(")){
                    auto id=metaName();
                    require(slots.emplace(id,args.size()).second,"duplicate binding parameter "+id);
                    expect(":");args.push_back(name());expect(")");
                }else args.push_back(name());
                string sep;
                if(quoted()){
                    auto token=peek();++pos;
                    sep=token.substr(1,token.size()-2);
                    bool paired=after.empty()&&sep==symbol&&peek()=="as"&&(unicodeMark(symbol)||symbol=="|");
                    require(paired||operatorWord(sep)||unicodeMark(sep)||sep=="["||sep=="]"||sep==","||sep==":"||sep==".",
                            "invalid mixfix separator "+sep);
                    require(paired||(!ops.count(sep)&&sep!=symbol)||sep=="[","separator conflicts with operator "+sep);
                }
                after.push_back(sep);
                if(sep.empty())break;
            }while(peek()!="as");
            expect("as");
            auto ctor=name();
            require(symbol!="|"||(after.size()==1&&after.front()==symbol),"expected paired delimiter");
            int power=0;
            if(take("mixfix")){
                require(isdigit((unsigned char)peek()[0]),"expected mixfix precedence");
                power=stoi(peek());++pos;
                require(power>0&&power<=999,"precedence outside 1..999");
            }
            displayAlias();
            return {ctor,"mixfix",power,move(after)};
        }
        require(mark||(symbol.size()==1&&string("=+-*/^!~&<>%").find(symbol)!=string::npos)
                ||symbol=="->","unsupported operator "+symbol);
        if(left.empty()&&peek()=="("){
            auto param=[&]{
                expect("(");auto id=metaName();expect(":");args.push_back(name());expect(")");
                return id;
            };
            auto x=param(),body=param();
            require(x!=body,"duplicate binding parameter");
            expect("as");auto ctor=name();expect("prefix");
            auto op=notation(ctor,symbol,"prefix");
            expect("binds");require(metaName()==x,"expected binding name "+x);
            expect("in");require(metaName()==body,"expected scope "+body);
            op.kind="binder";
            return ops[symbol]=op;
        }
        if(!left.empty())args.push_back(left);
        if(!left.empty()&&take("as")){
            auto ctor=name();expect("postfix");return notation(ctor,symbol,"postfix");
        }
        args.push_back(name());
        if(left.empty()&&peek()!="as")args.push_back(name());
        expect("as");string ctor=name(),kind=fixity(name());
        bool binder=left.empty()&&args.size()==2;
        require(binder?kind=="binder":left.empty()?kind=="prefix":
            (kind=="left"||kind=="right"||kind=="non"),"invalid operator form");
        return notation(ctor,symbol,kind);
    }
    Op notation(const string& ctor,const string& symbol,const string& kind){
        int power=0;
        if(kind!="binder"){
            require(isdigit((unsigned char)peek()[0]),"expected precedence");
            power=stoi(peek());++pos;
            require(power>0&&power<=999,"precedence outside 1..999");
            for(auto& it:ops){
                auto& o=it.second;
                if(o.power==power&&kind!="prefix"&&o.kind!="prefix"&&kind!="postfix"&&o.kind!="postfix")
                    require(o.kind==kind,"mixed associativity");
            }
        }
        displayAlias();
        return ops[symbol]={ctor,kind,power};
    }
    string lastDisplay;
    void displayAlias(){
        lastDisplay.clear();
        if(take("display")){
            displayText();
            lastDisplay=tokens[pos-1].first;
        }
    }
    void displayText(){
        require(quoted()&&peek().size()>2,"expected quoted display alias");
        auto q=peek();++pos;
        bool math=false;
        for(size_t i=1;i+1<q.size();++i)if(q[i]=='$'){
            require(math||q[i+1]!='$',"empty math segment");
            math=!math;
        }
        require(!math,"unclosed math segment");
    }
    string expressionName(){
        if(!quoted())return metaName();
        require(peek().size()>2,"empty expression name");
        return "$"+tokens[pos++].first;
    }
    string metaName(){
        expect("$");
        auto n=name();
        require(isalpha((unsigned char)n[0])&&n.find('.')==string::npos,"invalid metavariable $"+n);
        return "$"+n;
    }
    Tree primary(){
        if(isdigit((unsigned char)peek()[0])){
            auto digits=peek();++pos;
            require(digits.size()==1||digits[0]!='0',"leading zero in nat");
            return Tree(digits);
        }
        if(take("(")){auto t=expr();expect(")");return t;}
        if(take("@"))return Tree("@"+termName());
        if(peek()=="$"||quoted()){
            auto n=expressionName();
            if(sourceOps&&peek()=="("){
                auto xs=list([&]{return expr();});
                require(!xs.empty(),"empty template arguments");
                return {n,move(xs)};
            }
            return Tree(n);
        }
        bool quote=pos+2<tokens.size()&&tokens[pos+1].first=="["&&tokens[pos+2].first=="[";
        if(sourceOps&&(quote||(pos+1<tokens.size()&&tokens[pos+1].first=="("))){
            if(auto table=sourceOps(qualify(peek()),quote)){
                require(quote||!ops.count(peek()),"translation conflicts with operator "+peek());
                auto head=reference();
                auto outer=move(ops);
                ops=*table;
                vector<Tree> args;
                if(quote){
                    expect("[");expect("[");
                    args.push_back(expr());
                    expect("]");expect("]");
                }else args=list([&]{return expr();});
                ops=move(outer);
                // Parse template arguments only after restoring the target notation.
                if(peek()=="("){
                    auto actual=list([&]{return expr();});
                    require(!actual.empty()&&args.size()==1,"expected one source and nonempty target arguments");
                    args.emplace_back("#actual",move(actual));
                }
                return {(quote?"#source:":"#inline:")+head,move(args)};
            }
        }
        if(ops.count(peek())){
            auto op=ops.at(peek());++pos;
            if(op.kind=="mixfix"){
                vector<Tree> args;
                for(auto& sep:op.after){
                    args.push_back(expr(sep.empty()?op.power:0));
                    if(!sep.empty())expect(sep);
                }
                return {op.ctor,move(args)};
            }
            if(op.kind=="prefix")return Tree(op.ctor,{expr(op.power)});
            require(op.kind=="binder","missing left operand");
            vector<Tree> ids;
            do{
                require(ids.size()<128,"too many binders");
                if(peek()=="$"){ids.emplace_back(metaName());continue;}
                bool explicitName=take("@");
                ids.emplace_back((explicitName?"@":"")+termName());
            }while(!take(","));
            auto body=expr(op.power);
            for(auto i=ids.rbegin();i!=ids.rend();++i){
                vector<Tree> children{*i};children.push_back(move(body));
                body=Tree(op.ctor,move(children));
            }
            return body;
        }
        string h=termName();
        if(peek()=="("){
            auto args=list([&]{
                auto arg=expr();
                if(take(":"))return Tree("#field:"+reference(true),{move(arg)});
                return arg;
            });
            // These builtins take a declaration name in their first position.
            // A bare name elsewhere may be a same-spelled object constructor.
            if((h=="Syntax.system"||h=="Syntax.quote"||h=="system_code"||h=="endpoints"||h=="infer")&&!args.empty()&&args[0].args.empty())
                args[0].tag=checked(qualify(args[0].tag));
            return {h,move(args)};
        }
        return Tree(h);
    }
    void checkHeight(const Tree& t,int level=0)const{
        if(level>240)throw Limit{};
        for(auto& child:t.args)checkHeight(child,level+1);
    }
    Tree expr(int minimum=0){
        Frame guard(depth);
        auto t=primary();int lastNon=-1,chain=0;
        // A single bracket followed by a name and := denotes substitution.
        // Leave ordinary mixfix brackets and source quotations untouched.
        while(peek()=="["&&pos+2<tokens.size()){
            auto k=pos+1;
            if(tokens[k].first=="$"||tokens[k].first=="@")++k;
            if(k+2>=tokens.size()||tokens[k+1].first!=":"||tokens[k+2].first!="=")break;
            ++pos;
            auto x=primary();expect(":");expect("=");
            auto value=expr();expect("]");
            if(++chain>240)throw Limit{};
            t=Tree("#substitute",{move(t),move(x),move(value)});
        }
        while(ops.count(peek())){
            auto op=ops.at(peek());
            if(op.kind=="mixfix"||op.kind=="binder"||op.kind=="prefix"||op.power<minimum)break;
            if(++chain>240)throw Limit{};
            require(op.power!=lastNon,"non-associative operator needs parentheses");
            if(op.kind=="non")lastNon=op.power;
            ++pos;
            vector<Tree> children;
            children.push_back(move(t));
            if(op.kind=="postfix"){t=Tree(op.ctor,move(children));continue;}
            children.push_back(expr(op.power+(op.kind=="right"?0:1)));
            t=Tree(op.ctor,move(children));
        }
        checkHeight(t);
        return t;
    }
    Tree params(bool defer=false){
        set<string> seen;
        return {"Params",list([&]{
            string x=metaName();require(seen.insert(x).second,"duplicate parameter "+x);
            expect(":");return Tree(x,{Tree(defer?checked(qualify(name())):reference(true))});
        })};
    }
};
Tree replace_vars(Tree t,const Env&e){
    if(e.empty())return t;
    if(t.args.empty())return e.count(t.tag)?e.at(t.tag):t;
    for(auto&x:t.args.edit())x=replace_vars(move(x),e);
    return t;
}
bool match(const Tree&p,const Tree&v,Env&e){
    if(p.args.empty()&&p.tag=="_")return true;
    if(p.args.empty()&&p.tag[0]=='$'){
        if(e.count(p.tag))return e.at(p.tag)==v;
        e[p.tag]=v;return true;
    }
    if(p.tag!=v.tag||p.args.size()!=v.args.size())return false;
    for(size_t i=0;i<p.args.size();i++)if(!match(p.args[i],v.args[i],e))return false;
    return true;
}
