struct TemplateFold {
    string input,result;
    Tree params;
    map<string,Macro> branches;
};
map<string,TemplateFold> templateFolds;
// Inline-only abstraction over free target names of a unary map result.
map<string,Tree> outputSlots;

// Plan a whole object expression before running any translation. Keep one
// witness of ambiguity per alternative, avoiding products of child choices.
struct Reading { string type; Tree plan; string ambiguity; };
using Readings=vector<Reading>;
const Reading* selectReading(const Readings& xs,const string& wanted,string& ambiguity){
    const Reading* first=nullptr;
    for(auto& x:xs){
        tick();
        if(!wanted.empty()&&!accepts(x.type,wanted))continue;
        if(first){
            ambiguity=first->plan.tag.substr(8)+" or "+x.plan.tag.substr(8);
            break;
        }
        first=&x;
        if(!x.ambiguity.empty())ambiguity=x.ambiguity;
    }
    return first;
}
string inlineGroup(const string& name)const{
    return endpoints.count(name)?name:name.substr(0,name.rfind('.'));
}
Readings readings(const Tree& t,const string& lang,const Types& vars,const string& target,bool input=false){
    Frame frame(depth);tick();
    bool quote=t.tag.compare(0,8,"#source:")==0;
    bool call=quote||t.tag.compare(0,8,"#inline:")==0;
    if(!call&&t.args.empty()){
        require(!input||!vars.count(t.tag),"inline translation needs concrete input "+t.tag);
        return {{sortOf(syntax(t,lang,vars),vars,lang,lang),t,{}}};
    }
    string name=call?t.tag.substr(8):t.tag,group=inlineGroup(name),src=lang;
    if(!call&&!localOps.count(lang)&&name.rfind(lang+".",0)==0&&!macros.count(name))
        name=name.substr(lang.size()+1);
    if(!call&&macros.count(lang+"."+name)&&visible(lang+"."+name))name=lang+"."+name;
    string ctor=localOps.count(lang)&&name.find('.')==string::npos?lang+"."+name:name;
    string innerTarget=target;
    if(quote){
        // A proof fixes the target system. A standalone expr only fixes its language.
        innerTarget=name;
        src=langOf(name);
    }else if(call){
        require(!signature.count(ctor)&&!macros.count(name),"ambiguous translation and constructor "+name);
        auto& ends=endpoints.at(group).args;
        require(langOf(ends[1].tag)==lang,"translation target language mismatch "+group);
        innerTarget=ends[0].tag;
        src=langOf(innerTarget);
    }
    vector<Readings> children;
    bool applied=call&&t.args.size()==2&&t.args.back().tag=="#actual";
    if(applied){
        children.push_back(readings(t.args[0],src,vars,innerTarget,true));
        for(auto& a:t.args.back().args)children.push_back(readings(a,lang,vars,target,input));
    }else for(auto& a:t.args){
        bool annotated=a.tag.rfind("#field:",0)==0;
        require(!annotated||(!call&&signature.count(ctor)),"field annotation requires constructor");
        auto& child=annotated?a.args[0]:a;
        children.push_back(readings(child,src,vars,innerTarget,input||call));
    }
    Readings out;
    auto candidate=[&](string head,string result,const vector<string>& params){
        if(params.size()!=children.size())return;
        Reading r{result,Tree(head),{}};
        for(size_t i=0;i<params.size();++i){
            auto choice=selectReading(children[i],params[i],r.ambiguity);
            if(!choice)return;
            r.plan.args.push_back(choice->plan);
        }
        // Only explicit S[[...]] requests the source spelling.
        if(quote)r.plan.abbreviation=1;
        out.push_back(move(r));
    };
    auto types=[](const Tree& params){
        vector<string> ts;
        for(auto& p:params.args)ts.push_back(p.args[0].tag);
        return ts;
    };
    auto addMaps=[&](const string& group){
        bool automatic=quote||name==group;
        string prefix=group+".";
        if(applied){
            for(auto it=outputSlots.lower_bound(prefix);it!=outputSlots.end()&&it->first.compare(0,prefix.size(),prefix)==0;++it){
                tick();
                if(!automatic&&it->first!=name)continue;
                auto& f=functions.at(it->first).args;
                auto ts=types(it->second);
                ts.insert(ts.begin(),f[1].args[0].args[0].tag);
                candidate("#inline:"+it->first,f[2].tag,ts);
            }
            for(auto it=templateFolds.lower_bound(prefix);it!=templateFolds.end()&&it->first.compare(0,prefix.size(),prefix)==0;++it){
                tick();
                if(!automatic&&it->first!=name)continue;
                auto& form=it->second;
                auto ts=types(form.params);
                ts.insert(ts.begin(),form.input);
                candidate("#inline:"+it->first,form.result,ts);
            }
            return;
        }
        for(auto it=functions.lower_bound(prefix);it!=functions.end()&&it->first.compare(0,prefix.size(),prefix)==0;++it){
            tick();
            if(!automatic&&it->first!=name)continue;
            if(outputSlots.count(it->first))continue;
            auto& f=it->second.args;
            auto ts=types(f[1]);
            if((automatic&&ts.size()!=1)||!inLanguage(f[2].tag,lang))continue;
            if(all_of(ts.begin(),ts.end(),[&](auto& ty){return inLanguage(ty,src);}))
                candidate("#inline:"+it->first,f[2].tag,ts);
        }
    };
    if(quote){
        // The canonical image is independent of user translations.
        if(lang=="Delta.Tree"&&(target.empty()||target=="Delta.Syntax")&&!applied){
            require(children.size()==1,"syntax quotation expects one object");
            for(auto& choice:children[0])if(inLanguage(choice.type,src))
                out.push_back({"Delta.Tree.Node",Tree("#quoted:"+name,{choice.plan}),choice.ambiguity});
            require(!out.empty(),"no syntax object for "+name);
            return out;
        }
        for(auto& entry:endpoints){
            tick();
            if(!visible(entry.first))continue;
            auto& ends=entry.second.args;
            if(ends[0].tag!=name)continue;
            if(target.empty()?langOf(ends[1].tag)!=lang:ends[1].tag!=target)continue;
            addMaps(entry.first);
        }
        require(!out.empty(),"no matching translation from "+name+" to "+(target.empty()?lang:target));
    }else if(call){
        addMaps(group);
    }else if(exprTemplates.count(name)){
        auto& m=exprTemplates.at(name);
        candidate(name,m.result,types(m.params));
    }else if(macros.count(name)){
        auto& m=macros.at(name);
        candidate(name,m.result,types(m.params));
    }else{
        require(signature.count(ctor)&&owner.at(ctor)==lang,"unknown or foreign constructor "+ctor);
        auto fits=[&](size_t i,const string& ty){
            auto& tag=t.args[i].tag;
            if(tag.rfind("#field:",0)==0&&tag.substr(7)!=ty)return false;
            string why;
            return selectReading(children[i],ty,why)!=nullptr;
        };
        if(segmented(ctor))name=ctor=specialize(ctor,children.size(),fits);
        auto& sig=signature.at(ctor);
        for(size_t i=0;i<children.size();++i)if(t.args[i].tag.rfind("#field:",0)==0)
            require(validArity(ctor,children.size())&&fits(i,fieldType(ctor,children.size(),i)),
                    "wrong argument annotation in "+ctor);
        if(repeated.count(ctor)){
            require(validArity(ctor,children.size()),"arity "+ctor);
            vector<string> fields;
            for(size_t i=0;i<children.size();++i)fields.push_back(fieldType(ctor,children.size(),i));
            candidate(name,sig.first,fields);
        }else candidate(name,sig.first,sig.second);
    }
    require(!out.empty(),"no matching inline translation or argument sorts for "+name);
    return out;
}
// Only the source tree controls recursion. Target arguments are syntax, never
// evaluated or matched. Child images and parameters share abbr hygiene.
Tree applyFold(const TemplateFold& form,const string& group,const Tree& source,
               const vector<Tree>& actual,const Types& vars){
    Frame frame(depth);tick();
    auto& fields=signature.at(source.tag).second;
    vector<Tree> slots=actual;
    for(size_t i=0;i<fields.size();++i){
        auto& child=source.args[i];
        if(fields[i]==form.input)slots.push_back(applyFold(form,group,child,actual,vars));
        else if(fields[i]=="nat")slots.push_back(child);
        else{
            auto& key=folds.at({group,fields[i]});
            slots.push_back(eval(Tree(key,{Tree("#child")}),{{"#child",child}}));
        }
    }
    return fillTemplate(form.branches.at(source.tag),source.tag,slots,vars,false);
}
Tree runInline(Tree t,const string& lang,const Types& vars){
    Tree call(t.tag.substr(8));
    const auto& system=endpoints.at(inlineGroup(call.tag)).args[0].tag;
    auto src=langOf(system);
    Tree original;
    vector<Tree> actual;
    if(templateFolds.count(call.tag)){
        auto& form=templateFolds.at(call.tag);
        auto source=syntax(t.args[0],src,vars);
        require(sortOf(source,{},src,src)==form.input,"template source mismatch");
        for(size_t i=1;i<t.args.size();++i){
            auto arg=syntax(t.args[i],lang,vars);
            require(accepts(sortOf(arg,vars,lang,lang),form.params.args[i-1].args[0].tag),"template argument mismatch");
            actual.push_back(move(arg));
        }
        auto result=applyFold(form,inlineGroup(call.tag),source,actual,vars);
        require(accepts(sortOf(result,vars,lang,lang),form.result),"template result mismatch");
        if(t.abbreviation)return keepSource(system,move(source),move(result),move(actual));
        return result;
    }
    auto& def=functions.at(call.tag).args;
    Env env;
    auto slots=outputSlots.find(call.tag);
    size_t inputs=slots==outputSlots.end()?t.args.size():1;
    for(size_t i=0;i<inputs;++i){
        auto arg=syntax(t.args[i],src,vars);
        auto actual=sortOf(arg,{},src,src);
        require(accepts(actual,def[1].args[i].args[0].tag),"inline argument mismatch");
        auto key="#arg"+to_string(i);
        if(t.abbreviation)original=arg;
        env.emplace(key,move(arg));
        call.args.emplace_back(key);
    }
    auto result=eval(call,env);
    require(accepts(sortOf(result,{},lang,lang),def[2].tag),"inline result mismatch");
    if(slots!=outputSlots.end()){
        for(size_t i=1;i<t.args.size();++i)actual.push_back(syntax(t.args[i],lang,vars));
        // The evaluator never receives target arguments. Substitute once,
        // after recursion, using the same hygiene as a binding abbreviation.
        Macro output{slots->second,move(result),true,def[2].tag};
        result=fillTemplate(output,call.tag,actual,vars,false);
        require(accepts(sortOf(result,vars,lang,lang),def[2].tag),"output parameter result mismatch");
    }
    if(t.abbreviation)return keepSource(system,move(original),move(result),move(actual));
    return result;
}
Tree inlineObject(Parser& p,const string& lang,const Types& vars,string wanted="",string target="",Tree* origin=nullptr){
    bool used=false;
    p.sourceOps=[&](const string& name,bool quote)->const map<string,Parser::Op>*{
        auto group=inlineGroup(name);
        if(!quote&&!endpoints.count(group))return nullptr;
        auto& system=quote?name:endpoints.at(group).args[0].tag;
        if(!systems.count(system)){
            require(!quote,"unknown source system "+name);
            return nullptr;
        }
        used=true;
        auto src=langOf(system);
        return localOps.count(src)?&localOps.at(src):&ops;
    };
    auto t=p.expr();
    p.sourceOps={};
    expandNumbers(t,target,wanted);
    if(!numerals.empty())p.checkHeight(t);
    if(used){
        auto xs=readings(t,lang,vars,target);
        string ambiguity;
        auto chosen=selectReading(xs,wanted,ambiguity);
        require(chosen,"no matching inline translation for "+wanted);
        require(ambiguity.empty(),"ambiguous inline translation: "+ambiguity);
        t=chosen->plan;
    }
    if(origin)*origin=t;
    t=syntax(move(t),lang,vars);
    if(used||!exprTemplates.empty())p.checkHeight(t);
    require(inLanguage(sortOf(t,vars,lang,lang),lang),"expected object expression");
    return t;
}
