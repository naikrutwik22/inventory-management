/* Explicitly selected local synthetic receipts. Never merged with real POS data. */
function buildLocalDemoReport(dataset, filters={}, now=new Date()) {
  if(dataset.is_demo!==true||!Array.isArray(dataset.receipts)||!Array.isArray(dataset.products))throw new Error('Invalid synthetic demo dataset');
  const cash=value=>Math.round(Number(value)*100),amount=value=>value/100;
  const indiaDay=value=>new Date(new Date(value).getTime()+330*60000).toISOString().slice(0,10);
  const shift=(day,count)=>{const date=new Date(day+'T00:00:00Z');date.setUTCDate(date.getUTCDate()+count);return date.toISOString().slice(0,10);};
  const today=indiaDay(now),year=+today.slice(0,4),month=today.slice(0,7),period=filters.period||'all';
  let start=null,end=null;
  if(period==='today')start=end=today;
  else if(period==='yesterday')start=end=shift(today,-1);
  else if(period==='7d'){start=shift(today,-6);end=today;}
  else if(period==='30d'){start=shift(today,-29);end=today;}
  else if(period==='month'){start=month+'-01';end=today;}
  else if(period==='previous_month'){end=shift(month+'-01',-1);start=end.slice(0,7)+'-01';}
  else if(period==='year'){start=year+'-01-01';end=today;}
  else if(period==='previous_year'){start=(year-1)+'-01-01';end=(year-1)+'-12-31';}
  else if(period==='custom'){
    start=filters.start;end=filters.end;
    for(const day of [start,end])if(!/^\d{4}-\d{2}-\d{2}$/.test(day||'')||!Number.isFinite(new Date(day+'T00:00:00Z').getTime())||new Date(day+'T00:00:00Z').toISOString().slice(0,10)!==day)throw new Error('Select valid custom dates');
    if(start>end)throw new Error('Start date must be on or before end date');
  }else if(period!=='all')throw new Error('Invalid receipt period');
  if(!['day','month'].includes(filters.group||'day'))throw new Error('Invalid time interval');
  const records=dataset.receipts.filter(r=>r.is_demo===true&&(!start||indiaDay(r.created_at)>=start)&&(!end||indiaDay(r.created_at)<=end));
  const trends=new Map(),payments=new Map(),weekdays=new Map(),products=new Map();
  let revenue=0,discounts=0,discounted=0,first=null,last=null;
  for(const receipt of records){
    const net=cash(receipt.total),discount=cash(receipt.discount||0),day=indiaDay(receipt.created_at),bucket=filters.group==='month'?day.slice(0,7):day;
    revenue+=net;discounts+=discount;if(discount>0)discounted++;
    if(!first||receipt.created_at<first)first=receipt.created_at;if(!last||receipt.created_at>last)last=receipt.created_at;
    const trend=trends.get(bucket)||{label:bucket,revenue:0,orders:0};trend.revenue+=net;trend.orders++;trends.set(bucket,trend);
    const payment=payments.get(receipt.payment_mode)||{label:receipt.payment_mode,revenue:0,orders:0};payment.revenue+=net;payment.orders++;payments.set(receipt.payment_mode,payment);
    const weekday=new Date(day+'T00:00:00Z').getUTCDay()+1,week=weekdays.get(weekday)||{weekday,revenue:0,orders:0};week.revenue+=net;week.orders++;weekdays.set(weekday,week);
    for(const item of receipt.items){
      const key=item.product_id,row=products.get(key)||{product_id:key,name:item.name,sku:item.sku,category:item.category||'Uncategorised',quantity:0,gross_revenue:0,actual_gross_profit:0,cost_snapshotted_lines:0,lines:0};
      const price=cash(item.price);row.quantity+=item.qty;row.gross_revenue+=price*item.qty;row.lines++;
      if(item.cost_price!==null&&item.cost_price!==undefined&&Number.isFinite(+item.cost_price)&&+item.cost_price>=0){row.actual_gross_profit+=(price-cash(item.cost_price))*item.qty;row.cost_snapshotted_lines++;}
      products.set(key,row);
    }
  }
  const items=[...products.values()].map(r=>({...r,gross_revenue:amount(r.gross_revenue),actual_gross_profit:r.cost_snapshotted_lines===r.lines?amount(r.actual_gross_profit):null}));
  const categories=new Map();
  for(const item of items){const row=categories.get(item.category)||{label:item.category,quantity:0,gross_revenue:0,products:0};row.quantity+=item.quantity;row.gross_revenue+=cash(item.gross_revenue);row.products++;categories.set(item.category,row);}
  const sorted=(rows,key)=>[...rows].sort((a,b)=>b[key]-a[key]||a.name?.localeCompare(b.name)||0);
  const priced=items.filter(r=>r.actual_gross_profit!==null),profit=priced.length===items.length&&items.length?amount(priced.reduce((sum,r)=>sum+cash(r.actual_gross_profit),0)-discounts):null;
  return {source:{collection:'local_synthetic_dataset',kind:'synthetic_demo_receipts',storage:dataset.presentation?'local_presentation_sqlite':'local_demo_file',is_demo:true,currency:'INR',timezone:'Asia/Kolkata',catalogue_source:dataset.catalogue_source},filters,has_history:dataset.receipts.length>0,total_history_orders:dataset.receipts.length,
    start:start?start+'T00:00:00+05:30':null,end_exclusive:end?shift(end,1)+'T00:00:00+05:30':null,
    summary:{orders:records.length,revenue:amount(revenue),discounts:amount(discounts),discounted_orders:discounted,undated_orders:0,first_receipt:first,last_receipt:last,average_order_value:records.length?Math.round(revenue/records.length)/100:null,items_sold:items.reduce((sum,r)=>sum+r.quantity,0),gross_product_revenue:amount(items.reduce((sum,r)=>sum+cash(r.gross_revenue),0)),cost_priced_products:priced.length,net_gross_profit:profit},
    trends:[...trends.values()].sort((a,b)=>a.label.localeCompare(b.label)).map(r=>({...r,revenue:amount(r.revenue)})),payments:[...payments.values()].sort((a,b)=>b.revenue-a.revenue).map(r=>({...r,revenue:amount(r.revenue)})),weekdays:[...weekdays.values()].sort((a,b)=>a.weekday-b.weekday).map(r=>({...r,revenue:amount(r.revenue)})),
    categories:[...categories.values()].sort((a,b)=>b.gross_revenue-a.gross_revenue).map(r=>({...r,gross_revenue:amount(r.gross_revenue)})),products:items,best_by_quantity:sorted(items,'quantity').slice(0,10),best_by_revenue:sorted(items,'gross_revenue').slice(0,10),least_selling:[...items].sort((a,b)=>a.quantity-b.quantity).slice(0,10),zero_sales:dataset.products.filter(p=>!products.has(p.id)).map(p=>({id:p.id,name:p.name})),
    note:'SYNTHETIC DEMO DATA · LOCAL DATASET. '+(dataset.note||'Sample receipt history for the local presentation sandbox')+' '+(dataset.catalogue_source||'Sample catalogue')+'. All displayed metrics are calculated from the selected demo receipts. Invoice revenue is after discounts; product revenue is before discounts. Profit uses recorded synthetic line costs. '+(dataset.presentation?'New demonstration receipts deduct stock only in the local sample database. MongoDB is unchanged.':'No database import or stock deduction has been performed.')+''};
}
if(typeof module!=='undefined')module.exports={buildLocalDemoReport};
