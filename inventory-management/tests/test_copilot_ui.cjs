// Exercise the actual chat code: text safety, errors, retry context and cancellation.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const nodes=new Map();
class Element{
 constructor(tag='div'){this.tag=tag;this.children=[];this.textContent='';this.value='';this.hidden=false;this.disabled=false;this.listeners={};this.scrollHeight=100;}
 append(...children){for(const c of children){c.parent=this;this.children.push(c);}}
 replaceChildren(...children){this.children=[];this.append(...children);}
 setAttribute(){} addEventListener(type,handler){this.listeners[type]=handler;}focus(){}
 remove(){if(this.parent)this.parent.children=this.parent.children.filter(x=>x!==this);}
 querySelector(){return {disabled:false};}
 set innerHTML(_){throw new Error('Chat must never inject HTML');}
}
const get=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id);};
get('cpSource').value='auto';get('cpHistorical').value='csv';
const context={document:{getElementById:get,createElement:t=>new Element(t),createTextNode:text=>Object.assign(new Element('#text'),{textContent:text})},window:{},console,AbortController,DOMException,setTimeout,clearTimeout,API_BASE_URL:'http://127.0.0.1:8002',fetch:null};
vm.createContext(context);vm.runInContext(fs.readFileSync(path.join(__dirname,'../frontend/copilot.js'),'utf8'),context);
const run=code=>vm.runInContext(code,context),tick=()=>new Promise(resolve=>setImmediate(resolve));
const flatten=n=>[n.textContent,...n.children.flatMap(flatten)].join(' ');
const answer={answer:'<img src=x onerror=alert(1)>',engine:'local_data_query',sources:[{name:'Sample products',is_demo:true}],metrics:[{label:'Gross profit',value:null,unit:'INR'}],table:{columns:[{key:'name',label:'Product'}],rows:[{name:'<script>bad()</script>'}]},plan:{source:'inventory',intent:'count'},notes:['Cost unavailable.']};
(async()=>{
 const rendered=run('cpRender('+JSON.stringify(answer)+')');assert.match(flatten(rendered),/<img src=x/);assert.match(flatten(rendered),/<script>/);assert.match(flatten(rendered),/Unavailable/);
 const evidenceAnswer={...answer,engine:'openai',evidence:[{id:'E1',kind:'search_project',data:{matches:[{title:'Architecture',excerpt:'<script>untrusted document</script>'}]}}]};
 const llmRendered=run('cpRender('+JSON.stringify(evidenceAnswer)+')');assert.match(flatten(llmRendered),/LLM \+ VERIFIED TOOLS/);assert.match(flatten(llmRendered),/<script>untrusted document/);
 // Failed-to-fetch produces an actionable message and retry remembers that question.
 context.fetch=async()=>{throw new TypeError('Failed to fetch');};get('copilotTextInput').value='First question';await run('cpSubmit()');
 const error=get('cpMessages').children.find(x=>x.className?.includes('cp-error'));assert.match(flatten(error),/Cannot reach the backend/);assert.equal(get('cpSend').disabled,false);
 let payload;context.fetch=async(url,options)=>{payload=JSON.parse(options.body);return {ok:true,json:async()=>answer};};get('copilotTextInput').value='Later question';await run('cpSubmit()');assert.equal(payload.query,'Later question');
 assert.equal(run('CP.messages.length'),2);assert.equal(run('CP.messages[0].content'),'Later question');
 get('copilotTextInput').value='Follow up naturally';await run('cpSubmit()');assert.equal(payload.messages.length,2);assert.equal(payload.messages[0].content,'Later question');assert.equal(run('CP.messages.length'),4);
 error.children.find(x=>x.tag==='button').listeners.click();await tick();assert.equal(payload.query,'First question','Older retry must not resend the newest unrelated question');
 assert.equal(payload.messages.length,0,'Retry must retain the original conversation context');
 // A new conversation cancels pending work and old responses cannot add an answer.
 let finish;context.fetch=async()=>({ok:true,json:()=>new Promise(resolve=>{finish=resolve;})});get('copilotTextInput').value='Pending';const pending=run('cpSubmit()');await tick();
 run('CP.generation++;CP.controller.abort();CP.controller=null;CP.previous=null;cpBusy(false);');get('cpMessages').replaceChildren();finish(answer);await pending;assert.equal(get('cpMessages').children.length,0);assert.equal(get('cpSend').disabled,false);
 // HTTP and non-JSON errors preserve the actual service failure.
 context.fetch=async()=>({ok:false,status:503,json:async()=>({detail:'Selected MongoDB is unavailable; no sample data substituted.'})});get('copilotTextInput').value='Count';await run('cpSubmit()');assert.match(flatten(get('cpMessages')),/no sample data substituted/);
 context.fetch=async()=>({ok:true,json:async()=>{throw new SyntaxError();}});get('copilotTextInput').value='Count';await run('cpSubmit()');assert.match(flatten(get('cpMessages')),/non-JSON/);
 context.fetch=async()=>({ok:true,json:async()=>({provider_configured:false,mode:'presentation',message:'LLM not connected.'})});run('window.initCopilot()');await tick();
 assert.match(get('cpStatus').textContent,/LLM not connected/);get('cpClear').listeners.click();assert.equal(run('CP.messages.length'),0);
 context.fetch=async(url,options)=>{assert.match(url,/connection-check/);assert.equal(options.body,'{}');return {ok:true,json:async()=>({ok:false,configured:false,message:'Add the backend key.'})};};
 await run('cpCheckConnection()');assert.match(get('cpEngineNotice').textContent,/backend key/);assert.equal(get('cpCheckConnection').disabled,false);
 context.fetch=async()=>({ok:true,json:async()=>({ok:true,configured:true,model:'test-model',message:'Verified.'})});await run('cpCheckConnection()');assert.match(get('cpStatus').textContent,/LLM connected/);
 console.log('Passed: Copilot text safety, evidence, conversation context, retry, cancellation, clear and truthful LLM connection checks');
})().catch(error=>{console.error(error);process.exitCode=1;});
