// An aborted, older response must never erase the newest successful report.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const nodes=new Map(),get=id=>{if(!nodes.has(id))nodes.set(id,{hidden:false,textContent:'',innerHTML:'',classList:{toggle(){}},setAttribute(){},append(){},parentElement:{querySelector(){return null;}},reportValidity(){return true;},elements:{period:{value:'all'},dataset:{value:'demo'},start:{},end:{}}});return nodes.get(id);};
const context={document:{getElementById:get,createElement(){return {};},querySelectorAll(){return [];}},FormData:function(){return [['dataset','demo'],['period','all']];},URLSearchParams,API_BASE_URL:'http://127.0.0.1:8002',PRESENTATION_MODE:true,AbortController,DOMException,console,fetch:null};
vm.createContext(context);vm.runInContext(fs.readFileSync(path.join(__dirname,'../frontend/analytics.js'),'utf8'),context);vm.runInContext('biRenderPos=()=>{};buildLocalDemoReport=data=>data;',context);
let rejectOld,resolveNew,call=0;
context.fetch=async()=>{call++;return {ok:true,json:()=>new Promise((resolve,reject)=>{if(call===1)rejectOld=reject;else resolveNew=resolve;})};};
(async()=>{
  const old=vm.runInContext("biLoad('Pos')",context);await new Promise(resolve=>setImmediate(resolve));
  const latest=vm.runInContext("biLoad('Pos')",context);await new Promise(resolve=>setImmediate(resolve));
  resolveNew({marker:'newest'});await latest;rejectOld(new DOMException('Old body was aborted','AbortError'));await old;
  assert.equal(vm.runInContext('BI.pos.marker',context),'newest');assert.equal(get('biPosMessage').textContent,'');assert.equal(get('biPosContent').hidden,false);
  console.log('Passed: an aborted older analytics response cannot overwrite the newest report');
})().catch(error=>{console.error(error);process.exitCode=1;});
