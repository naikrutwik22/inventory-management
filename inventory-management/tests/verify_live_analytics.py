"""Read-only integration verification against MongoDB and the running API.

Run with the backend dependencies installed. Never seeds or edits documents.
"""
import datetime as dt
from decimal import Decimal,ROUND_HALF_UP
import hashlib
import json
import os
from pathlib import Path
import time
import httpx
from dotenv import load_dotenv
from pymongo import MongoClient
import certifi

ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'backend'/'.env')
report={'checks':[],'requests':[]}

def check(label, actual, expected):
    assert actual==expected,f'{label}: {actual!r} != {expected!r}'
    report['checks'].append(label)

def cash(value):return float(Decimal(str(value)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))

def fingerprint(collection):
    h=hashlib.sha256()
    for row in collection.find({}).sort('_id',1):h.update(json.dumps(row,sort_keys=True,default=str).encode())
    return h.hexdigest()

if __name__=='__main__':
    db_client=MongoClient(os.getenv('MONGODB_URI') or os.getenv('MONGO_URI'),tlsCAFile=certifi.where(),serverSelectionTimeoutMS=12000)
    db=db_client[os.getenv('MONGODB_DATABASE','inventory_management')]
    before={n:db[n].count_documents({}) for n in ['products','historical_sales','dataset_stores','sales']}
    hashes={n:fingerprint(db[n]) for n in ['products','sales','dataset_stores']}
    products=list(db.products.find({}));receipts=list(db.sales.find({}))
    http=httpx.Client(base_url='http://127.0.0.1:8000',timeout=60)
    def get(path,params=None,status=200):
        start=time.monotonic();r=http.get(path,params=params);check(f'HTTP {path} {params or ""}',r.status_code,status)
        report['requests'].append({'path':path,'params':params,'status':r.status_code,'seconds':round(time.monotonic()-start,3)})
        return r.json()
    d=get('/analytics/overview');s=d['summary']
    direct=list(db.products.aggregate([{'$group':{'_id':None,'count':{'$sum':1},'cost':{'$sum':{'$multiply':['$quantity','$cost_price']}},'retail':{'$sum':{'$multiply':['$quantity','$unit_price']}},'low':{'$sum':{'$cond':[{'$lte':['$quantity','$low_stock_threshold']},1,0]}},'out':{'$sum':{'$cond':[{'$eq':['$quantity',0]},1,0]}}}}]))[0]
    for key,field in [('products','count'),('inventory_cost_value','cost'),('potential_retail_value','retail'),('low_stock','low'),('out_of_stock','out')]:check('Independent MongoDB '+key,s[key],direct[field])
    priced=[p for p in products if p.get('cost_price') is not None and p.get('unit_price') is not None]
    potential=sum(Decimal(str(p['quantity']))*(Decimal(str(p['unit_price']))-Decimal(str(p['cost_price']))) for p in priced)
    check('Potential profit excludes unknown costs',s['potential_gross_profit'],cash(potential))
    margins=[cash((Decimal(str(p['unit_price']))-Decimal(str(p['cost_price'])))/Decimal(str(p['unit_price']))*100) for p in priced if p['unit_price']>0]
    check('Unweighted average gross margin',s['average_gross_margin_pct'],round(sum(margins)/len(margins),2))
    metrics={'gross_margin':lambda p:cash((Decimal(str(p['unit_price']))-Decimal(str(p['cost_price'])))/Decimal(str(p['unit_price']))*100) if p['unit_price']>0 else None,'profit_per_unit':lambda p:cash(Decimal(str(p['unit_price']))-Decimal(str(p['cost_price']))),'potential_profit':lambda p:cash(Decimal(str(p['quantity']))*(Decimal(str(p['unit_price']))-Decimal(str(p['cost_price'])))),'inventory_value':lambda p:cash(Decimal(str(p['quantity']))*Decimal(str(p['cost_price'])))}
    for metric,fn in metrics.items():
        candidates=[p for p in priced if fn(p) is not None]
        expected=sorted(candidates,key=lambda p:(-fn(p),p['name']))[:10]
        check('Top 10 '+metric,[r['id'] for r in d['rankings'][metric]],[str(p['_id']) for p in expected])
    for category in d['categories']:
        group=[p for p in products if (p.get('category') or 'Uncategorised')==category['category']]
        check('Category product count '+category['category'],category['products'],len(group))
        group_margins=[metrics['gross_margin'](p) for p in group if p.get('cost_price') is not None and p['unit_price']>0]
        check('Category mean margin '+category['category'],category['average_gross_margin_pct'],round(sum(group_margins)/len(group_margins),2) if group_margins else None)
    category=d['options']['categories'][0]
    filtered=get('/analytics/overview',{'category':category})
    check('Category filter',filtered['summary']['products'],sum((p.get('category') or 'Uncategorised')==category for p in products))
    chosen=products[0]
    check('Individual product filter',get('/analytics/overview',{'product':str(chosen['_id'])})['summary']['products'],1)
    check('Supplier filter',get('/analytics/overview',{'supplier':chosen['supplier']})['summary']['products'],sum(p.get('supplier')==chosen['supplier'] for p in products))
    check('Negative margin filter',get('/analytics/overview',{'margin':'negative'})['summary']['products'],sum(p['unit_price']<p['cost_price'] for p in priced))
    check('Empty inventory filter',get('/analytics/overview',{'search':'no-such-product-xyz'})['summary']['products'],0)
    first=get('/analytics/product-profitability',{'page_size':100});second=get('/analytics/product-profitability',{'page_size':100,'page':2})
    check('Full export pagination count',len(first['rows'])+len(second['rows']),len(products))
    fav=get('/analytics/favorita/summary')
    expected=list(db.historical_sales.aggregate([{'$group':{'_id':None,'sales':{'$sum':'$total_sales'},'count':{'$sum':1},'first':{'$min':'$month'},'last':{'$max':'$month'}}}]))[0]
    check('Favorita record count',fav['summary']['records'],expected['count']);check('Favorita historical sales',round(fav['summary']['sales'],2),round(expected['sales'],2));check('Favorita date range',[fav['summary']['first_month'],fav['summary']['last_month']],[expected['first'],expected['last']])
    for key,field in [('trends','month'),('families','family'),('stores','store_nbr')]:
        grouped=list(db.historical_sales.aggregate([{'$group':{'_id':'$'+field,'sales':{'$sum':'$total_sales'}}}]))
        actual={str(r['label']):round(r['sales'],2) for r in fav[key]}
        check('Favorita independent '+key,actual,{str(r['_id']):round(r['sales'],2) for r in grouped})
    params={'year':'2017','month':'1','store':'1','family':'GROCERY I','promotion':'yes'}
    narrowed=get('/analytics/favorita/summary',params)
    records=list(db.historical_sales.find({'month':'2017-01','store_nbr':1,'family':'GROCERY I','total_onpromotion':{'$gt':0}}))
    check('Combined historical filters records',narrowed['summary']['records'],len(records));check('Combined historical filters sales',round(narrowed['summary']['sales'],2),round(sum(r['total_sales'] for r in records),2))
    for promotion,status in [('yes',{'$gt':0}),('no',0)]:
        expected_promo=list(db.historical_sales.aggregate([{'$match':{'total_onpromotion':status}},{'$group':{'_id':None,'sales':{'$sum':'$total_sales'}}}]))
        actual=next((r['sales'] for r in fav['promotions'] if r['label']==('With promotion activity' if promotion=='yes' else 'Without promotion activity')),0)
        check('Promotion group '+promotion,round(actual,2),round(expected_promo[0]['sales'] if expected_promo else 0,2))
    pos=get('/analytics/pos');check('Actual POS orders',pos['summary']['orders'],len(receipts));check('Actual POS final revenue',pos['summary']['revenue'],sum(r['total'] for r in receipts));check('No invented historical costs',all(r['actual_gross_profit'] is None for r in pos['products']),True)
    check('POS quantity',sum(r['quantity'] for r in pos['products']),sum(i['qty'] for r in receipts for i in r['items']))
    check('No POS in past year',get('/analytics/pos',{'period':'custom','start':'2000-01-01','end':'2000-12-31'})['summary']['orders'],0)
    get('/analytics/overview',{'page_size':999},422);get('/analytics/favorita/summary',{'group':'day'},422);get('/analytics/favorita/summary',{'store':'bad'},422);get('/analytics/pos',{'period':'custom','start':'bad','end':'bad'},422)
    for path in ['/analytics/top-products','/analytics/inventory-summary','/analytics/inventory-by-category','/analytics/low-stock']:get(path)
    after={n:db[n].count_documents({}) for n in before};check('All collection counts preserved',after,before)
    check('Products, receipts and store documents unchanged',{n:fingerprint(db[n]) for n in hashes},hashes)
    report['verified_inventory_summary']=s;report['collection_counts']=after;report['pos_summary']=pos['summary'];report['historical_summary']={k:v for k,v in fav['summary'].items() if k not in ['stores','families']};report['passed']=len(report['checks']);report['product_and_pos_document_hashes_preserved']=True
    target=ROOT/'tests'/'live_analytics_results.json';target.write_text(json.dumps(report,indent=2));print(json.dumps({'passed':report['passed'],'collections':after,'inventory':s,'pos':pos['summary'],'report':str(target)},indent=2))
    http.close();db_client.close()
