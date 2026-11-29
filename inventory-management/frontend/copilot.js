/* Conversation UI. All dynamic values are text nodes; no model HTML is trusted. */
const CP = {bound:false, previous:null, messages:[], controller:null, generation:0, last:null};
function cpEl(id){return document.getElementById(id);}
function cpNode(tag, cls, text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;}
function cpScroll(target=null){const log=cpEl('cpMessages');log.scrollTop=target?Math.max(0,target.offsetTop-12):log.scrollHeight;}
function cpWelcome(){
  const welcome=cpNode('div','cp-welcome');welcome.id='cpWelcome';welcome.append(cpNode('div','cp-welcome-icon','✧'),cpNode('h3','','What would you like to know about your shop?'),cpNode('p','','Ask about products, stock, suppliers, sales or profit.'));
  const prompts=cpNode('div','cp-prompts');
  for(const [label,q] of [['STOCK','Which products need restocking?'],['SALES','Which products sold the most this month?'],['SUPPLIERS','Show products grouped by supplier.'],['PROFIT','Which products earn the most profit?']]){
    const b=cpNode('button','cp-prompt');b.type='button';b.append(cpNode('small','',label),document.createTextNode(q+' ↗'));b.addEventListener('click',()=>{cpEl('copilotTextInput').value=q;cpSubmit();});prompts.append(b);
  }
  welcome.append(prompts);cpEl('cpMessages').append(welcome);
}
async function cpFetch(path,options={}){
  let r;try{r=await fetch(API_BASE_URL+path,{...options,headers:{'Content-Type':'application/json',...options.headers}});}catch(e){
    if(e.name==='AbortError')throw e;
    throw new Error('The assistant is unavailable right now. Please try again in a moment.');
  }
  let data;try{data=await r.json();}catch(e){if(e.name==='AbortError')throw e;throw new Error('I could not prepare a reply. Please try again.');}
  if(!r.ok)throw new Error('I could not check that just now. Please try again.');return data;
}
async function cpStatus(){
  try{
    const s=await cpFetch('/copilot/status');
    cpEl('cpStatus').textContent=s.provider_configured?'Business assistant ready':'Business answers available';
    if(cpEl('cpDataSharing')&&s.data_sharing)cpEl('cpDataSharing').textContent=s.data_sharing;
    const notice=cpEl('cpEngineNotice');notice.hidden=s.provider_configured;notice.textContent='AI replies are unavailable right now. Basic business answers may still work.';
    if(s.mode==='presentation'){
      cpEl('cpInventoryName').textContent='Sample inventory & POS';cpEl('cpInventoryNote').textContent='Local demonstration records. Edits and checkout affect this sample database only.';
      cpEl('cpHistorical').value='csv';cpEl('cpHistorical').querySelector('[value=mongo]').disabled=true;
    }
  }catch(e){cpEl('cpStatus').textContent='Assistant unavailable';const n=cpEl('cpEngineNotice');n.hidden=false;n.textContent='Please try again in a moment.';}
}
async function cpCheckConnection(){
  const b=cpEl('cpCheckConnection');b.disabled=true;b.textContent='Checking…';
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),30000);
  try{
    const s=await cpFetch('/copilot/connection-check',{method:'POST',body:'{}',signal:controller.signal});
    cpEl('cpStatus').textContent=s.ok?'Business assistant ready':(s.configured?'AI connection unavailable':'Business answers available');
    const n=cpEl('cpEngineNotice');n.hidden=false;n.textContent=s.ok?'The AI assistant is ready.':'The AI assistant is unavailable right now. Please try again later.';
  }catch(e){const n=cpEl('cpEngineNotice');n.hidden=false;n.textContent='Could not check AI availability. Please try again later.';}
  finally{clearTimeout(timer);b.disabled=false;b.textContent='Check AI connection';}
}
function cpCleanAnswer(answer){return String(answer||'').replace(/\s*\[E\d+\]/g,'').replace(/[ \t]+\n/g,'\n').trim();}
function cpRenderTable(data){
  const columns=data?.table?.columns,rows=data?.table?.rows;
  if(!Array.isArray(columns)||!columns.length||!Array.isArray(rows)||!rows.length)return null;
  const wrap=cpNode('div','cp-table-wrap'),table=document.createElement('table');table.className='cp-table';
  const head=document.createElement('thead'),header=document.createElement('tr');
  for(const col of columns)header.append(cpNode('th','',String(col.label||col.key||'')));
  head.append(header);table.append(head);
  const body=document.createElement('tbody');
  for(const row of rows.slice(0,10)){
    const tr=document.createElement('tr');
    for(const col of columns){
      const value=row?.[col.key];
      let shown=value==null?'Unavailable':String(value);
      if(typeof value==='number'&&Number.isFinite(value)){
        const label=String(col.label||'').toLowerCase(),key=String(col.key||'').toLowerCase();
        shown=/₹|inr|revenue|profit|cost|price|value/.test(label+' '+key)
          ?new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2}).format(value)
          :new Intl.NumberFormat('en-IN',{maximumFractionDigits:2}).format(value);
      }
      tr.append(cpNode('td','',shown));
    }
    body.append(tr);
  }
  table.append(body);wrap.append(table);return wrap;
}
function cpOrderNumber(value){return Number.isFinite(Number(value))?new Intl.NumberFormat('en-IN',{maximumFractionDigits:2}).format(Number(value)):'Unavailable';}
function cpOrderMoney(value){return value==null?'Unavailable':new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2}).format(Number(value));}
function cpRenderOrderDraft(article,draft){
  const card=cpNode('section','cp-order-draft');card.append(cpNode('h4','','Purchase order draft'));
  for(const order of draft.orders||[]){
    const group=cpNode('div','cp-order-group');group.append(cpNode('strong','',order.supplier));
    const table=document.createElement('table');table.className='cp-order-table';
    const head=document.createElement('thead'),hr=document.createElement('tr');
    for(const label of ['Product','SKU','In stock','Order qty','Cost / unit','Est. cost'])hr.append(cpNode('th','',label));head.append(hr);table.append(head);
    const body=document.createElement('tbody');
    for(const item of order.items||[]){
      const row=document.createElement('tr');
      for(const value of [item.name,item.sku,cpOrderNumber(item.current_stock),cpOrderNumber(item.quantity)+' '+item.unit,cpOrderMoney(item.unit_cost),cpOrderMoney(item.estimated_cost)])row.append(cpNode('td','',String(value??'')));
      body.append(row);
    }
    table.append(body);group.append(table);
    group.append(cpNode('p','cp-order-total','Estimated supplier total: '+cpOrderMoney(order.estimated_total)));
    card.append(group);
  }
  if(draft.not_orderable_count)card.append(cpNode('p','cp-order-note',draft.not_orderable_count+' low-stock products were left out because their reorder quantity is not set.'));
  if(draft.is_demo)card.append(cpNode('p','cp-order-note','This is a sample order from demonstration inventory, not a real supplier order.'));
  card.append(cpNode('p','cp-order-note','Approval saves this order in the app. Supplier sending is not connected, so it will remain unsent.'));
  const button=cpNode('button','cp-order-approve','Approve and save order');button.type='button';
  button.addEventListener('click',async()=>{
    if(!window.confirm('Approve this exact purchase order? It will be saved in the app and will not be sent to the supplier.'))return;
    button.disabled=true;button.textContent='Saving approved order…';
    try{
      const saved=await cpFetch('/copilot/purchase-orders/confirm',{method:'POST',body:JSON.stringify({token:draft.token})});
      card.append(cpNode('p','cp-order-result',saved.answer));button.remove();
    }catch(e){button.disabled=false;button.textContent='Approve and save order';card.append(cpNode('p','cp-order-error',e.message));}
  });
  card.append(button);article.append(card);
}
function cpRender(data){
  const article=cpNode('article','cp-message cp-message-assistant');
  article.append(cpNode('p','',cpCleanAnswer(data.answer)||'I could not prepare a reply. Please try again.'));
  const table=cpRenderTable(data);if(table)article.append(table);
  if(data.purchase_order_draft)cpRenderOrderDraft(article,data.purchase_order_draft);
  return article;
}
function cpBusy(busy){cpEl('cpSend').disabled=busy;cpEl('cpStop').hidden=!busy;cpEl('cpSource').disabled=busy;cpEl('cpHistorical').disabled=busy;}
async function cpSubmit(retryBody=null){
  if(CP.controller)return;
  const input=cpEl('copilotTextInput'),q=retryBody?retryBody.query:input.value.trim();if(!q)return;
  const body=retryBody||{query:q,source:cpEl('cpSource').value,historical_source:cpEl('cpHistorical').value,previous:CP.previous,messages:CP.messages.map(m=>({...m}))};CP.last=body;
  cpEl('cpWelcome')?.remove();if(!retryBody)cpEl('cpMessages').append(cpNode('article','cp-message cp-message-user',q));input.value='';
  const pending=cpNode('div','cp-thinking','Checking your business information…');pending.setAttribute('role','status');cpEl('cpMessages').append(pending);cpBusy(true);cpScroll();
  const controller=new AbortController(),generation=++CP.generation;CP.controller=controller;let timedOut=false;
  const timer=setTimeout(()=>{timedOut=true;controller.abort();},100000);let completed=null;
  try{
    const data=await cpFetch('/copilot/query',{method:'POST',body:JSON.stringify(body),signal:controller.signal});
    if(generation!==CP.generation)return;
    CP.previous=data.plan?.source!=='help'?data.plan:CP.previous;completed=cpRender(data);cpEl('cpMessages').append(completed);
    CP.messages=[...(body.messages||[]),{role:'user',content:q},{role:'assistant',content:cpCleanAnswer(data.answer).slice(0,6000)}].slice(-12);
    if(['openai','openrouter'].includes(data.engine))cpEl('cpStatus').textContent='Business assistant ready';
  }catch(e){
    if(generation!==CP.generation)return;
    const error=cpNode('article','cp-message cp-error');error.setAttribute('role','alert');error.append(cpNode('p','',e.name==='AbortError'?(timedOut?'That took too long. Please try again.':'Request stopped. No changes were made.'):e.message));
    const retryButton=cpNode('button','cp-text-button','Retry question');retryButton.type='button';retryButton.addEventListener('click',()=>{error.remove();cpSubmit(body);});error.append(retryButton);cpEl('cpMessages').append(error);
  }finally{clearTimeout(timer);pending.remove();if(generation===CP.generation){CP.controller=null;cpBusy(false);cpScroll(completed);input.focus({preventScroll:true});}}
}
window.submitCopilotQuery=cpSubmit;
window.initCopilot=function(){
  if(!CP.bound){
    CP.bound=true;cpWelcome();cpEl('cpSend').addEventListener('click',()=>cpSubmit());
    cpEl('copilotTextInput').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();cpSubmit();}});
    cpEl('cpStop').addEventListener('click',()=>CP.controller?.abort());
    cpEl('cpCheckConnection').addEventListener('click',cpCheckConnection);
    cpEl('cpClear').addEventListener('click',()=>{CP.generation++;CP.controller?.abort();CP.controller=null;CP.previous=null;CP.messages=[];CP.last=null;cpBusy(false);cpEl('cpMessages').replaceChildren();cpWelcome();cpEl('copilotTextInput').value='';cpEl('copilotTextInput').focus();});
    for(const id of ['cpSource','cpHistorical'])cpEl(id).addEventListener('change',()=>{CP.previous=null;});
  }
  cpStatus();
};
