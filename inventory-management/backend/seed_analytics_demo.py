"""Add synthetic analytics receipts to an isolated collection, without stock changes.

python seed_analytics_demo.py --count 1500 --as-of 2026-11-20
Re-running only inserts missing deterministic IDs; existing documents are kept.
"""
import argparse
import datetime as dt
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import random
from zoneinfo import ZoneInfo

COLLECTION='analytics_demo_sales'
BATCH='retail-analytics-demo-v1'
INDIA=ZoneInfo('Asia/Kolkata')


def cents(value):
    if value is None or isinstance(value,bool):return None
    try:
        n=Decimal(str(value))
        return int((n*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP)) if n.is_finite() and n>=0 else None
    except (ValueError,ArithmeticError):return None


def build_demo_receipts(products,count=1500,as_of=None,days=540,seed=713):
    """Pure deterministic generator. Prices are copied, never written to products."""
    if not 1<=count<=100000:raise ValueError('Count must be between 1 and 100000')
    if days<1:raise ValueError('Days must be positive')
    as_of=as_of or dt.datetime.now(INDIA).date()
    eligible=[p for p in products if p.get('_id') is not None and cents(p.get('unit_price')) not in [None,0] and cents(p.get('cost_price')) is not None]
    eligible.sort(key=lambda p:str(p['_id']))
    if not eligible:raise ValueError('No priced catalogue products are available for demo generation')
    rng=random.Random(seed)
    dates=[as_of-dt.timedelta(days=days-i-1) for i in range(days)]
    weights=[(1.5 if date.weekday()>=5 else 1)*(1.25 if date.month in [10,11,12] else 1) for date in dates]
    choices=list(range(len(eligible)))
    product_weights=[2.2 if any(word in (p.get('category') or '').lower() for word in ['snack','staple','dairy']) else 1 for p in eligible]
    documents=[]
    for seq in range(count):
        date=dates[seq%days] if seq<days else rng.choices(dates,weights=weights,k=1)[0]
        timestamp=dt.datetime.combine(date,dt.time(rng.randint(8,21),rng.randint(0,59),rng.randint(0,59)),INDIA).astimezone(dt.timezone.utc)
        basket_size=rng.randint(1,min(6,len(eligible)))
        indices=[seq%len(eligible)]
        while len(indices)<basket_size:
            choice=rng.choices(choices,weights=product_weights,k=1)[0]
            if choice not in indices:indices.append(choice)
        items=[];subtotal=0;cost_total=0
        for i in indices:
            product=eligible[i];qty=rng.choices([1,2,3,4,5,8],weights=[42,28,14,8,6,2],k=1)[0]
            price,cost=cents(product['unit_price']),cents(product['cost_price'])
            subtotal+=price*qty;cost_total+=cost*qty
            items.append({'product_id':str(product['_id']),'sku':product.get('sku',''),'name':product.get('name') or 'Demo product','category':product.get('category') or 'Uncategorised','qty':qty,'unit':product.get('unit') or 'Unit','price':price/100,'cost_price':cost/100,'subtotal':price*qty/100,'cost_source':'catalogue_snapshot_for_synthetic_simulation'})
        discount_pct=rng.choices([0,5,10,15],weights=[68,17,11,4],k=1)[0]
        discount=(subtotal*discount_pct+50)//100
        documents.append({'_id':f'{BATCH}:{seq+1:06d}','invoice_id':f'DEMO-{seq+1:06d}','is_demo':True,'data_source':'synthetic_analytics_demo','demo_batch':BATCH,'demo_sequence':seq+1,'created_at':timestamp,'customer':'Synthetic demo basket','items':items,'subtotal':subtotal/100,'discount':discount/100,'total':(subtotal-discount)/100,'simulated_cost':cost_total/100,'simulated_net_gross_profit':(subtotal-discount-cost_total)/100,'payment_mode':rng.choices(['UPI','Cash','Card','Credit'],weights=[49,29,17,5],k=1)[0],'generation_note':'Synthetic receipt, not an actual sale. Prices and costs are catalogue snapshots at generation, not observed historical prices. Weekday and seasonal variation is simulated.'})
    return documents


def fingerprint(collection):
    h=hashlib.sha256()
    for row in collection.find({}).sort('_id',1):h.update(json.dumps(row,sort_keys=True,default=str).encode())
    return h.hexdigest()


def seed(db,count=1500,as_of=None):
    from pymongo import UpdateOne
    protected=['products','sales','historical_sales','dataset_stores']
    before_counts={name:db[name].count_documents({}) for name in protected}
    before_hashes={name:fingerprint(db[name]) for name in ['products','sales','dataset_stores']}
    historical_before=list(db.historical_sales.aggregate([{'$group':{'_id':None,'sales':{'$sum':'$total_sales'},'promotions':{'$sum':'$total_onpromotion'}}}]))
    products=list(db.products.find({}, {'name':1,'sku':1,'category':1,'unit':1,'cost_price':1,'unit_price':1}))
    documents=build_demo_receipts(products,count,as_of)
    collection=db[COLLECTION]
    collection.create_index([('created_at',1)],name='analytics_demo_created_at')
    result=collection.bulk_write([UpdateOne({'_id':row['_id']},{'$setOnInsert':row},upsert=True) for row in documents],ordered=False)
    stats=list(collection.aggregate([{'$match':{'demo_batch':BATCH}},{'$group':{'_id':None,'receipts':{'$sum':1},'line_items':{'$sum':{'$size':'$items'}},'units':{'$sum':{'$sum':'$items.qty'}},'revenue':{'$sum':'$total'},'discounts':{'$sum':'$discount'},'simulated_net_gross_profit':{'$sum':'$simulated_net_gross_profit'},'first_receipt':{'$min':'$created_at'},'last_receipt':{'$max':'$created_at'},'payment_methods':{'$addToSet':'$payment_mode'}}}]))[0]
    after_counts={name:db[name].count_documents({}) for name in protected}
    after_hashes={name:fingerprint(db[name]) for name in before_hashes}
    historical_after=list(db.historical_sales.aggregate([{'$group':{'_id':None,'sales':{'$sum':'$total_sales'},'promotions':{'$sum':'$total_onpromotion'}}}]))
    assert before_counts==after_counts,'Protected collection counts changed during demo generation'
    assert before_hashes==after_hashes,'Protected operational documents changed during demo generation'
    assert historical_before==historical_after,'Historical aggregate values changed during demo generation'
    return {'collection':COLLECTION,'batch':BATCH,'inserted':result.upserted_count,'modified':result.modified_count,'stats':{k:v for k,v in stats.items() if k!='_id'},'protected_counts':after_counts,'protected_document_hashes_preserved':True,'historical_aggregates_preserved':True,'synthetic':True}


if __name__=='__main__':
    import os
    from dotenv import load_dotenv
    from pymongo import MongoClient
    import certifi
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local',action='store_true',help='Generate a local demo file from the sample catalogue without connecting to MongoDB')
    parser.add_argument('--count',type=int,default=1500)
    parser.add_argument('--as-of',type=dt.date.fromisoformat)
    args=parser.parse_args()
    if args.local:
        import ast
        tree=ast.parse((Path(__file__).parent/'seed_products.py').read_text())
        definition=next(node.value for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='DEMO_PRODUCTS' for target in node.targets))
        products=ast.literal_eval(definition)
        for product in products:product['_id']='demo-catalog:'+product['sku']
        rows=build_demo_receipts(products,args.count,args.as_of)
        payload={'version':1,'is_demo':True,'batch':BATCH,'catalogue_source':'Project sample catalogue in backend/seed_products.py; not a live database snapshot','note':'Synthetic receipts for analytics practice, not actual sales. Prices and costs come from the project sample catalogue. No real receipts, inventory or Favorita records were changed.', 'products':[{'id':str(p['_id']),'name':p['name'],'sku':p['sku'],'category':p.get('category') or 'Uncategorised'} for p in products], 'receipts':rows}
        target=Path(__file__).resolve().parents[1]/'frontend'/'data'/'analytics-demo-sales.json'
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(payload,default=lambda value:value.isoformat(),separators=(',',':')))
        report={'mode':'local_synthetic_dataset','database_written':False,'receipts':len(rows),'line_items':sum(len(r['items']) for r in rows),'units':sum(i['qty'] for r in rows for i in r['items']),'products':len({i['product_id'] for r in rows for i in r['items']}),'revenue':round(sum(r['total'] for r in rows),2),'discounts':round(sum(r['discount'] for r in rows),2),'simulated_net_gross_profit':round(sum(r['simulated_net_gross_profit'] for r in rows),2),'first_receipt':min(r['created_at'] for r in rows).isoformat(),'last_receipt':max(r['created_at'] for r in rows).isoformat(),'payment_methods':sorted({r['payment_mode'] for r in rows}),'file':str(target)}
        (Path(__file__).resolve().parents[1]/'tests'/'demo_data_results.json').write_text(json.dumps(report,indent=2))
        print(json.dumps(report,indent=2))
        raise SystemExit(0)
    load_dotenv(Path(__file__).parent/'.env')
    uri=os.getenv('MONGODB_URI') or os.getenv('MONGO_URI')
    if not uri:raise SystemExit('MongoDB is not configured')
    client=MongoClient(uri,tlsCAFile=certifi.where(),serverSelectionTimeoutMS=12000)
    report=seed(client[os.getenv('MONGODB_DATABASE','inventory_management')],args.count,args.as_of)
    target=Path(__file__).resolve().parents[1]/'tests'/'demo_data_results.json'
    target.write_text(json.dumps(report,default=str,indent=2))
    print(json.dumps(report,default=str,indent=2))
    client.close()
