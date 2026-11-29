"""Read-only retail BI. Inventory, receipts and historical benchmarks never mix.

Small operational catalogues are projected once per request (10,000-row guard).
Large historical/receipt collections are aggregated in MongoDB using one facet.
"""
import calendar
import datetime as dt
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import math
import re
from zoneinfo import ZoneInfo

INDIA = ZoneInfo('Asia/Kolkata')
PRODUCT_FIELDS = {'name':1,'sku':1,'category':1,'quantity':1,'cost_price':1,'unit_price':1,'low_stock_threshold':1,'supplier':1}
METRICS = {'gross_margin':'gross_margin_pct','profit_per_unit':'profit_per_unit','potential_profit':'potential_profit','inventory_value':'inventory_cost_value'}


def number(value):
    if value is None or isinstance(value,bool):
        return None
    try:
        n=Decimal(str(value))
        return n if n.is_finite() and n>=0 else None
    except (InvalidOperation, ValueError):
        return None


def money(value):
    return float(value.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)) if value is not None else None


def product_economics(p):
    cost,sell,stock,threshold=(number(p.get(k)) for k in ['cost_price','unit_price','quantity','low_stock_threshold'])
    profit=sell-cost if cost is not None and sell is not None else None
    margin=money(profit/sell*100) if profit is not None and sell>0 else None
    markup=money(profit/cost*100) if profit is not None and cost>0 else None
    status='unknown' if stock is None else 'out' if stock==0 else 'unknown' if threshold is None else 'low' if stock<=threshold else 'healthy'
    issues=[]
    if cost is None:issues.append('Missing or invalid cost price')
    if sell is None:issues.append('Missing or invalid selling price')
    if cost==0:issues.append('Zero cost; markup undefined')
    if sell==0:issues.append('Zero selling price; margin undefined')
    if stock is None:issues.append('Missing or invalid stock')
    if threshold is None:issues.append('Missing or invalid reorder level')
    target=threshold*2 if threshold is not None else None
    # No arbitrary minimum order: a zero reorder level needs an explicit target.
    purchase=max(Decimal(0),target-stock) if target is not None and stock is not None and stock<=threshold else Decimal(0)
    return {'id':str(p.get('_id','')), 'name':p.get('name') or 'Unnamed product','sku':p.get('sku') or '', 'category':p.get('category') or 'Uncategorised','supplier':p.get('supplier') or 'Unspecified',
            'cost_price':money(cost),'selling_price':money(sell),'stock':float(stock) if stock is not None else None,'reorder_level':float(threshold) if threshold is not None else None,
            'profit_per_unit':money(profit),'gross_margin_pct':margin,'markup_pct':markup,
            'inventory_cost_value':money(stock*cost) if stock is not None and cost is not None else None,
            'potential_retail_value':money(stock*sell) if stock is not None and sell is not None else None,
            'potential_profit':money(stock*profit) if stock is not None and profit is not None else None,
            'stock_status':status, 'high_stock':bool(stock is not None and threshold is not None and threshold>0 and stock>4*threshold),
            'issues':issues,'target_stock':float(target) if target is not None else None,
            'stock_deficit':float(max(Decimal(0),threshold-stock)) if stock is not None and threshold is not None else None,
            'suggested_purchase_qty':float(purchase),'estimated_purchase_cost':money(purchase*cost) if cost is not None else None}


def total(rows,key):
    return money(sum((Decimal(str(p[key])) for p in rows if p.get(key) is not None),Decimal(0)))


def inventory_report(products, params=None):
    p=params or {}
    rows=[product_economics(d) for d in products if d.get('name') or d.get('sku')]
    all_rows=rows
    if p.get('category'):rows=[r for r in rows if r['category']==p['category']]
    if p.get('product'):rows=[r for r in rows if r['id']==p['product']]
    if p.get('supplier'):rows=[r for r in rows if r['supplier']==p['supplier']]
    if p.get('search'):
        q=p['search'].strip().casefold();rows=[r for r in rows if q in ' '.join(str(r[k]) for k in ['name','sku','category','supplier']).casefold()]
    if p.get('margin')=='positive':rows=[r for r in rows if r['profit_per_unit'] is not None and r['profit_per_unit']>0]
    if p.get('margin')=='negative':rows=[r for r in rows if r['profit_per_unit'] is not None and r['profit_per_unit']<0]
    if p.get('margin')=='invalid':rows=[r for r in rows if r['issues'] and (r['cost_price'] in [None,0] or r['selling_price'] in [None,0])]
    if p.get('stock')=='low':rows=[r for r in rows if r['stock'] is not None and r['reorder_level'] is not None and r['stock']<=r['reorder_level']]
    elif p.get('stock') in ['out','healthy']:rows=[r for r in rows if r['stock_status']==p['stock']]
    complete=[r for r in rows if r['potential_profit'] is not None]
    margins=[r['gross_margin_pct'] for r in rows if r['gross_margin_pct'] is not None]
    cost,retail=total(rows,'inventory_cost_value'),total(rows,'potential_retail_value')
    profit=total(complete,'potential_profit')
    summary={'products':len(rows),'catalog_products':len(all_rows),'inventory_cost_value':cost,'potential_retail_value':retail,'potential_gross_profit':profit,
             'average_gross_margin_pct':round(sum(margins)/len(margins),2) if margins else None,'margin_products':len(margins),'profit_priced_products':len(complete),
             'paired_inventory_cost_value':total(complete,'inventory_cost_value'),'paired_potential_retail_value':total(complete,'potential_retail_value'),'uncosted_retail_value':total([r for r in rows if r['cost_price'] is None],'potential_retail_value'),
             'cost_valued_products':sum(r['inventory_cost_value'] is not None for r in rows),'retail_valued_products':sum(r['potential_retail_value'] is not None for r in rows),
             'low_stock':sum(r['stock'] is not None and r['reorder_level'] is not None and r['stock']<=r['reorder_level'] for r in rows),
             'out_of_stock':sum(r['stock_status']=='out' for r in rows),'healthy_stock':sum(r['stock_status']=='healthy' for r in rows),
             'negative_margin':sum(r['profit_per_unit'] is not None and r['profit_per_unit']<0 for r in rows),'invalid_or_zero_prices':sum(r['cost_price'] in [None,0] or r['selling_price'] in [None,0] for r in rows),
             'high_stock':sum(r['high_stock'] for r in rows),'unknown_stock':sum(r['stock_status']=='unknown' for r in rows),
             'profit_coverage_note':'Potential profit includes only products with valid stock and both prices. Cost and retail totals each use their own known prices; their difference is not comparable when coverage differs.',
             'margin_method':'Unweighted mean of product gross margins with selling price > 0; zero-stock products are included.'}
    ranks={m:sorted([r for r in rows if r[key] is not None],key=lambda r:(-r[key],r['name']))[:10] for m,key in METRICS.items()}
    categories=[]
    for name in sorted(set(r['category'] for r in rows)):
        group=[r for r in rows if r['category']==name];gm=[r['gross_margin_pct'] for r in group if r['gross_margin_pct'] is not None]
        categories.append({'category':name,'products':len(group),'stock':sum(r['stock'] or 0 for r in group),'inventory_cost_value':total(group,'inventory_cost_value') if any(r['inventory_cost_value'] is not None for r in group) else None,'potential_retail_value':total(group,'potential_retail_value'),'potential_profit':total(group,'potential_profit') if any(r['potential_profit'] is not None for r in group) else None,'cost_valued_products':sum(r['inventory_cost_value'] is not None for r in group),'profit_priced_products':sum(r['potential_profit'] is not None for r in group),'average_gross_margin_pct':round(sum(gm)/len(gm),2) if gm else None,'margin_products':len(gm),'low_stock':sum(r['stock'] is not None and r['reorder_level'] is not None and r['stock']<=r['reorder_level'] for r in group)})
    restock=[r for r in rows if r['stock'] is not None and r['reorder_level'] is not None and r['stock']<=r['reorder_level']]
    restock.sort(key=lambda r:(r['stock']!=0,-r['suggested_purchase_qty'],r['name']))
    page,size=int(p.get('page',1)),int(p.get('page_size',15));pages=max(1,math.ceil(len(rows)/size));page=min(page,pages)
    sort=p.get('sort','name');reverse=p.get('direction','asc')=='desc'
    valid=sorted([r for r in rows if r.get(sort) is not None],key=lambda r:(r[sort],r['id']),reverse=reverse)
    ordered=valid+[r for r in rows if r.get(sort) is None]
    return {'source':{'collection':'products','kind':'operational_inventory','currency':'INR'},'filters':p,'summary':summary,'rankings':ranks,'categories':categories,
            'stock_health':[{'label':label,'count':sum(r['stock_status']==key for r in rows)} for key,label in [('healthy','Healthy'),('low','Low (positive stock)'),('out','Out of stock'),('unknown','Unknown')]],
            'catalogue_performance':{'highest_margin':ranks['gross_margin'][0] if ranks['gross_margin'] else None,'lowest_margin':min((r for r in rows if r['gross_margin_pct'] is not None),key=lambda r:r['gross_margin_pct'],default=None),'highest_profit_per_unit':ranks['profit_per_unit'][0] if ranks['profit_per_unit'] else None,
                                    'negative_products':[r for r in rows if r['profit_per_unit'] is not None and r['profit_per_unit']<0], 'invalid_price_products':[r for r in rows if r['cost_price'] in [None,0] or r['selling_price'] in [None,0]]},
            'risks':[r for r in rows if r['stock_status'] in ['low','out','unknown'] or r['high_stock'] or r['profit_per_unit'] is not None and r['profit_per_unit']<0],
            'restocking':{'rule':'Target stock = 2 × reorder level. Suggested purchase = max(0, target − current stock), only for stock ≤ reorder level. Reorder level 0 requires a manual target; no minimum quantity is invented.', 'items':restock,'estimated_cost':total(restock,'estimated_purchase_cost'),'unpriced_recommendations':sum(r['estimated_purchase_cost'] is None for r in restock)},
            'table':{'rows':ordered[(page-1)*size:page*size],'total':len(rows),'page':page,'pages':pages,'page_size':size},
            'options':{'categories':sorted(set(r['category'] for r in all_rows)),'suppliers':sorted(set(r['supplier'] for r in all_rows)),'products':[{'id':r['id'],'name':r['name']} for r in all_rows]}}


def validate_inventory(params):
    p={k:str(v) for k,v in params.items() if v not in [None,'']}
    enums={'margin':['all','positive','negative','invalid'],'stock':['all','low','out','healthy'],'direction':['asc','desc'],'sort':['name','category','supplier','stock','cost_price','selling_price','profit_per_unit','gross_margin_pct','markup_pct','inventory_cost_value','potential_retail_value','potential_profit']}
    for key,values in enums.items():
        if key in p and p[key] not in values:raise ValueError(f'Invalid {key}')
    for key,lo,hi in [('page',1,1000000),('page_size',1,100)]:
        if key in p:
            try:
                if not lo<=int(p[key])<=hi:raise ValueError()
            except ValueError:raise ValueError(f'{key} must be between {lo} and {hi}')
    for key in ['search','category','supplier','product']:
        if len(p.get(key,''))>150:raise ValueError(f'{key} is too long')
    return p


def pos_date_range(p, now=None):
    now=now or dt.datetime.now(INDIA)
    today=now.date();preset=p.get('period','all')
    starts={'today':today,'yesterday':today-dt.timedelta(days=1),'7d':today-dt.timedelta(days=6),'30d':today-dt.timedelta(days=29),'month':today.replace(day=1),'previous_month':(today.replace(day=1)-dt.timedelta(days=1)).replace(day=1),'year':today.replace(month=1,day=1),'previous_year':dt.date(today.year-1,1,1)}
    ends={'yesterday':today-dt.timedelta(days=1),'previous_month':today.replace(day=1)-dt.timedelta(days=1),'previous_year':dt.date(today.year-1,12,31)}
    if preset=='all':return None,None
    if preset=='custom':
        try:start,end=dt.date.fromisoformat(p['start']),dt.date.fromisoformat(p['end'])
        except (KeyError,ValueError):raise ValueError('Custom POS range requires valid start and end dates')
    elif preset in starts:start,end=starts[preset],ends.get(preset,today)
    else:raise ValueError('Invalid POS period')
    if start>end:raise ValueError('Start date must not follow end date')
    return dt.datetime.combine(start,dt.time.min,INDIA).astimezone(dt.timezone.utc),dt.datetime.combine(end+dt.timedelta(days=1),dt.time.min,INDIA).astimezone(dt.timezone.utc)


class BusinessAnalytics:
    def __init__(self, db):self.db=db

    def inventory(self, params):
        p=validate_inventory(params)
        documents=list(self.db['products'].find({},PRODUCT_FIELDS).limit(10001))
        if len(documents)>10000:raise ValueError('Catalogue exceeds the 10,000 product analysis limit')
        return inventory_report(documents,p)

    def favorita(self, params):
        p={k:str(v) for k,v in params.items() if v not in [None,'']}
        if p.get('group','month') not in ['month','year']:raise ValueError('MongoDB Favorita supports monthly or yearly aggregation; daily data is not stored')
        if p.get('promotion','all') not in ['all','yes','no']:raise ValueError('Invalid promotion filter')
        if p.get('order','desc') not in ['asc','desc']:raise ValueError('Invalid ranking order')
        if p.get('year'):
            if not re.fullmatch(r'\d{4}',p['year']):raise ValueError('Invalid year')
        if p.get('month'):
            if not p['month'].isdigit() or not 1<=int(p['month'])<=12:raise ValueError('Invalid month')
        for key in ['start','end']:
            if p.get(key):
                try:p[key]=dt.date.fromisoformat(p[key]).isoformat()
                except ValueError:raise ValueError(f'Invalid {key} date')
        if p.get('start') and p.get('end') and p['start']>p['end']:raise ValueError('Start date must not follow end date')
        match={}
        if p.get('year'):match['month']={'$gte':p['year']+'-01','$lte':p['year']+'-12'}
        conditions=[]
        if match:conditions.append(match)
        if p.get('month'):conditions.append({'month':{'$regex':'-'+str(int(p['month'])).zfill(2)+'$'}})
        if p.get('start'):conditions.append({'month':{'$gte':p['start'][:7]}})
        if p.get('end'):conditions.append({'month':{'$lte':p['end'][:7]}})
        if p.get('store'):
            try:store=int(p['store'])
            except ValueError:raise ValueError('Store must be an integer')
            if not 1<=store<=100000:raise ValueError('Invalid store')
            conditions.append({'store_nbr':store})
        if len(p.get('family',''))>150:raise ValueError('Family is too long')
        if p.get('family'):conditions.append({'family':p['family']})
        if p.get('promotion')=='yes':conditions.append({'total_onpromotion':{'$gt':0}})
        if p.get('promotion')=='no':conditions.append({'total_onpromotion':0})
        query={'$and':conditions} if conditions else {}
        source=self.db['historical_sales']
        totalfacet={'records':{'$sum':1},'sales':{'$sum':'$total_sales'},'promotions':{'$sum':'$total_onpromotion'},'first_month':{'$min':'$month'},'last_month':{'$max':'$month'},'stores':{'$addToSet':'$store_nbr'},'families':{'$addToSet':'$family'}}
        def group(key):return [{'$group':{'_id':key,'sales':{'$sum':'$total_sales'},'promotions':{'$sum':'$total_onpromotion'},'records':{'$sum':1}}}]
        bucket={'$substrBytes':['$month',0,4]} if p.get('group')=='year' else '$month'
        facets={'summary':[{'$group':{'_id':None,**totalfacet}}], 'trends':group(bucket)+[{'$sort':{'_id':1}}],
                'families':group('$family')+[{'$sort':{'sales':-1,'_id':1}}], 'stores':group('$store_nbr')+[{'$sort':{'sales':-1,'_id':1}}],
                'promotions':group({'$cond':[{'$gt':['$total_onpromotion',0]},'With promotion activity','Without promotion activity']}),
                'family_trends':group({'period':bucket,'family':'$family'})+[{'$sort':{'_id.period':1,'_id.family':1}}],
                'promotion_trends':group({'period':bucket,'promotion':{'$cond':[{'$gt':['$total_onpromotion',0]},'With promotion activity','Without promotion activity']}})+[{'$sort':{'_id.period':1}}]}
        aggregate=list(source.aggregate([{'$match':query},{'$facet':facets}],allowDiskUse=True,maxTimeMS=30000))[0]
        # Metadata is a second bounded aggregation, never a Python scan of 99,792 records.
        metadata=list(source.aggregate([{'$group':{'_id':None,**totalfacet}}],maxTimeMS=30000))
        global_summary=metadata[0] if metadata else {'records':0,'sales':0,'promotions':0,'stores':[],'families':[],'first_month':None,'last_month':None}
        summary=aggregate['summary'][0] if aggregate['summary'] else {'records':0,'sales':0,'promotions':0,'stores':[],'families':[],'first_month':None,'last_month':None}
        def clean(r):return {('label' if k=='_id' else k):v for k,v in r.items()}
        stores={s['store_nbr']:s for s in self.db['dataset_stores'].find({},{'_id':0})}
        store_rows=[{**clean(r),**stores.get(r['_id'],{})} for r in aggregate['stores']]
        # Granularity is verified by checking the actual stored document shape.
        sample=source.find_one({},{'_id':0,'month':1,'date':1,'total_sales':1})
        if sample and not (isinstance(sample.get('month'),str) and re.fullmatch(r'\d{4}-\d{2}',sample['month']) and 'total_sales' in sample):
            raise ValueError('Historical schema differs from the audited monthly format; analytics requires a schema review')
        return {'source':{'collections':['historical_sales','dataset_stores'],'kind':'favorita_historical','unit':'sales volume (units / weight)','granularity':'month'},'filters':p,'summary':{k:v for k,v in summary.items() if k!='_id'},'dataset':{k:v for k,v in global_summary.items() if k!='_id'},
                'trends':[clean(r) for r in aggregate['trends']], 'families':[clean(r) for r in aggregate['families']], 'stores':store_rows,
                'promotions':[{**clean(r),'average_sales_per_record':r['sales']/r['records'] if r['records'] else None} for r in aggregate['promotions']],
                'family_trends':[clean(r) for r in aggregate['family_trends']], 'promotion_trends':[clean(r) for r in aggregate['promotion_trends']],
                'options':{'stores':list(stores.values()),'families':sorted(global_summary['families'])},
                'note':'Stored records are monthly aggregates. Date bounds select whole containing months, not individual days. Promotion status means any promotion activity in the store-family-month; these are not isolated promoted-item sales. Comparisons are descriptive, not causal.'}

    def pos(self, params):
        p={k:str(v) for k,v in params.items() if v not in [None,'']}
        dataset=p.get('dataset','actual')
        if dataset not in ['actual','demo']:raise ValueError('Dataset must be actual or demo')
        is_demo=dataset=='demo'
        collection_name='analytics_demo_sales' if is_demo else 'sales'
        source_query={'is_demo':True,'data_source':'synthetic_analytics_demo'} if is_demo else {'is_demo':{'$ne':True}}
        collection=self.db[collection_name]
        start,end=pos_date_range(p)
        if p.get('group','day') not in ['day','month']:raise ValueError('Invalid POS interval')
        match={'created_at':{'$gte':start,'$lt':end}} if start else {}
        pattern='%Y-%m' if p.get('group')=='month' else '%Y-%m-%d'
        def convertible(field):return {'$convert':{'input':field,'to':'double','onError':None,'onNull':None}}
        dateconvert={'$convert':{'input':'$created_at','to':'date','onError':None,'onNull':None}}
        base=[{'$match':source_query},{'$set':{'created_at':dateconvert}}]
        if match:base.append({'$match':match})
        # Existing receipts have reliable item prices, quantities and IDs, but no cost snapshots.
        base.append({'$facet':{
            'summary':[{'$group':{'_id':None,'orders':{'$sum':1},'revenue':{'$sum':'$total'},'discounts':{'$sum':'$discount'},'discounted_orders':{'$sum':{'$cond':[{'$gt':['$discount',0]},1,0]}},'first_receipt':{'$min':'$created_at'},'last_receipt':{'$max':'$created_at'},'undated_orders':{'$sum':{'$cond':[{'$eq':['$created_at',None]},1,0]}}}}],
            'trends':[{'$match':{'created_at':{'$ne':None}}},{'$group':{'_id':{'$dateToString':{'date':'$created_at','format':pattern,'timezone':'Asia/Kolkata'}},'revenue':{'$sum':'$total'},'orders':{'$sum':1}}},{'$sort':{'_id':1}}],
            'payments':[{'$group':{'_id':{'$ifNull':['$payment_mode','Unknown']},'revenue':{'$sum':'$total'},'orders':{'$sum':1}}},{'$sort':{'revenue':-1}}],
            'weekdays':[{'$match':{'created_at':{'$ne':None}}},{'$group':{'_id':{'$dayOfWeek':{'date':'$created_at','timezone':'Asia/Kolkata'}},'revenue':{'$sum':'$total'},'orders':{'$sum':1}}},{'$sort':{'_id':1}}],
            'items':[{'$unwind':'$items'},{'$set':{'line_qty':convertible('$items.qty'),'line_price':convertible('$items.price'),'line_cost':convertible('$items.cost_price')}},
                     {'$group':{'_id':{'id':{'$ifNull':['$items.product_id',{'$ifNull':['$items.productId','']}]},'sku':{'$ifNull':['$items.sku','']},'name':'$items.name'},'quantity':{'$sum':'$line_qty'},'gross_revenue':{'$sum':{'$multiply':['$line_qty','$line_price']}},'cost_snapshotted_lines':{'$sum':{'$cond':[{'$and':[{'$ne':['$line_cost',None]},{'$gte':['$line_cost',0]}]},1,0]}},'lines':{'$sum':1},'snapshotted_gross_profit':{'$sum':{'$cond':[{'$and':[{'$ne':['$line_cost',None]},{'$gte':['$line_cost',0]}]},{'$multiply':['$line_qty',{'$subtract':['$line_price','$line_cost']}]},0]}}}},{'$sort':{'quantity':-1}}]
        }})
        result=list(collection.aggregate(base,allowDiskUse=True,maxTimeMS=30000))[0]
        count=collection.count_documents(source_query)
        product_rows=list(self.db['products'].find({},{'name':1,'sku':1,'category':1}).limit(10001))
        selected_ids=set();items=[]
        for r in result['items']:
            identity=r.pop('_id');r.update({'product_id':str(identity.get('id','')),'sku':identity.get('sku',''),'name':identity.get('name') or 'Unknown product'})
            # Catalogue matching uses a persistent ID, then a unique SKU; never a family mapping.
            match_product=next((x for x in product_rows if str(x['_id'])==r['product_id']),None)
            if match_product is None and r['sku']:
                candidates=[x for x in product_rows if x.get('sku')==r['sku']]
                match_product=candidates[0] if len(candidates)==1 else None
            if match_product:selected_ids.add(str(match_product['_id']))
            r['category']=(match_product.get('category') or 'Uncategorised') if match_product else 'Unmatched catalogue product'
            r['actual_gross_profit']=r.pop('snapshotted_gross_profit') if r['cost_snapshotted_lines']==r['lines'] else None
            items.append(r)
        summary=result['summary'][0] if result['summary'] else {'orders':0,'revenue':0,'discounts':0,'undated_orders':0}
        summary.pop('_id',None)
        summary['average_order_value']=round(summary['revenue']/summary['orders'],2) if summary['orders'] else None
        summary['items_sold']=sum(r['quantity'] for r in items)
        summary['gross_product_revenue']=round(sum(r['gross_revenue'] for r in items),2)
        priced=[r for r in items if r['actual_gross_profit'] is not None]
        summary['cost_priced_products']=len(priced)
        summary['net_gross_profit']=round(sum(r['actual_gross_profit'] for r in priced)-summary['discounts'],2) if items and len(priced)==len(items) else None
        categories={}
        for row in items:
            group=categories.setdefault(row['category'],{'label':row['category'],'quantity':0,'gross_revenue':0,'products':0})
            group['quantity']+=row['quantity'];group['gross_revenue']+=row['gross_revenue'];group['products']+=1
        note=('SYNTHETIC DEMO DATA: simulated receipts in a separate collection, not actual sales. Receipt prices and costs are copied from the catalogue at generation, not observed historical prices. Weekday and seasonal variation is simulated. Real receipts and stock are unchanged. ' if is_demo else '')+'Receipt revenue uses final invoice totals. Product revenue is before invoice discounts. Gross profit requires recorded receipt-line costs; current catalogue costs are never substituted during analytics. Category and zero-sales listings match product IDs or unique SKUs.'
        return {'source':{'collection':collection_name,'kind':'synthetic_demo_receipts' if is_demo else 'actual_pos_receipts','is_demo':is_demo,'currency':'INR','timezone':'Asia/Kolkata'},'filters':p,'start':start.isoformat() if start else None,'end_exclusive':end.isoformat() if end else None,
                'has_history':count>0,'total_history_orders':count,'summary':summary,'trends':[{**r,'label':r.pop('_id')} for r in result['trends']], 'payments':[{**r,'label':r.pop('_id')} for r in result['payments']],
                'products':items,'best_by_quantity':sorted(items,key=lambda r:-r['quantity'])[:10],'best_by_revenue':sorted(items,key=lambda r:-r['gross_revenue'])[:10], 'least_selling':sorted(items,key=lambda r:r['quantity'])[:10],
                'weekdays':[{'weekday':r['_id'],'revenue':r['revenue'],'orders':r['orders']} for r in result.get('weekdays',[])],
                'categories':sorted(categories.values(),key=lambda r:-r['gross_revenue']),
                'zero_sales':[{'id':str(x['_id']),'name':x.get('name','Unnamed product')} for x in product_rows if str(x['_id']) not in selected_ids],
                'note':note}


def receipt_report(receipts, products, params):
    """Presentation receipts use the same definitions as BusinessAnalytics.pos.

    Sample SQLite rows are already validated receipts, not inferred stock movement.
    No customer identifiers are returned to chat.
    """
    start,end=pos_date_range(params); selected=[];items={};payments={};trends={};gross_profit=number(0);discounts=number(0);costs_complete=True
    catalogue={str(p['_id']):p for p in products}
    for r in receipts:
        try:
            when=dt.datetime.fromisoformat(str(r['created_at']).replace('Z','+00:00'))
            if when.tzinfo is None:when=when.replace(tzinfo=dt.timezone.utc)
        except (ValueError,TypeError,KeyError):continue
        if start and not start<=when<end:continue
        selected.append(r)
        discount=number(r.get('discount',0))
        if discount is None:costs_complete=False
        else:discounts+=discount
        key=when.astimezone(INDIA).strftime('%Y-%m' if params.get('group')=='month' else '%Y-%m-%d')
        trend=trends.setdefault(key,{'label':key,'revenue':0,'orders':0});trend['revenue']+=r['total'];trend['orders']+=1
        payment=payments.setdefault(r.get('payment_mode','Unknown'),{'label':r.get('payment_mode','Unknown'),'revenue':0,'orders':0});payment['revenue']+=r['total'];payment['orders']+=1
        for line in r.get('items',[]):
            cost,price,qty=(number(line.get(k)) for k in ['cost_price','price','qty'])
            if any(v is None for v in [cost,price,qty]):costs_complete=False
            else:gross_profit+=(price-cost)*qty
            pid=str(line.get('product_id') or line.get('productId') or '');p=catalogue.get(pid,{})
            row=items.setdefault(pid,{'product_id':pid,'sku':p.get('sku',''),'name':line.get('name') or p.get('name','Unknown'),'category':p.get('category','Unmatched catalogue product'),'quantity':0,'gross_revenue':0})
            row['quantity']+=line['qty'];row['gross_revenue']+=line['qty']*line['price']
    revenue=round(sum(r['total'] for r in selected),2)
    return {'source':{'kind':'sample_pos','collection':'local SQLite receipts','is_demo':True,'currency':'INR','timezone':'Asia/Kolkata'},
            'has_history':bool(receipts),'total_history_orders':len(receipts),'start':start.isoformat() if start else None,'end_exclusive':end.isoformat() if end else None,
            'summary':{'orders':len(selected),'revenue':revenue,'average_order_value':round(revenue/len(selected),2) if selected else None,'items_sold':sum(r['quantity'] for r in items.values()),'net_gross_profit':money(gross_profit-discounts) if selected and costs_complete else None},
            'products':list(items.values()),'payments':list(payments.values()),'trends':[trends[k] for k in sorted(trends)],
            'note':'Sample receipts only. Invoice revenue is after discounts; product revenue is before invoice discounts. Dates use Asia/Kolkata.'}

