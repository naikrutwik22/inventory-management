"""Real-data repositories and calendar-aware demand preprocessing.

Adapters return one point per native period, with explicit completeness. Missing
store-family cells make an aggregate unknown rather than understating its sum.
"""
import calendar
import datetime as dt
import math
from contextlib import closing
from business_analytics import INDIA, number
from favorita_history import HistoricalExplorer,CsvHistoryRepository,HistoricalSourceUnavailable
from favorita_mongo import MongoHistoryRepository
from demand_models import next_period,quantile,outlier_bounds,InsufficientData


def parse_date(value):
    if isinstance(value,dt.datetime):return value.date()
    if isinstance(value,dt.date):return value
    return dt.date.fromisoformat(str(value))


def finite(value):
    if value is None or isinstance(value,bool):return None
    try:n=float(value)
    except (ValueError,TypeError):return None
    return n if math.isfinite(n) and n>=0 else None


def bounds(q,meta):
    start=parse_date(q.start_date or meta['min_date']);end=parse_date(q.end_date or meta['max_date'])
    if start>end:raise ValueError('Start date must not follow end date.')
    if start<parse_date(meta['min_date']) or end>parse_date(meta['max_date']):
        raise ValueError(f"Selected dates exceed source coverage ({meta['min_date']} to {meta['max_date']}).")
    if meta['native_granularity']=='month':
        if q.granularity!='month':raise ValueError('Stored monthly totals support monthly forecasts only; daily or weekly data cannot be recovered.')
        if start.day!=1 or end.day!=calendar.monthrange(end.year,end.month)[1]:raise ValueError('Monthly source bounds must cover whole calendar months.')
    return start,end


class DemandSources:
    def __init__(self,db=None,csv_repository=None):
        self.db=db;self.csv=csv_repository or CsvHistoryRepository();self.mongo=MongoHistoryRepository(db)

    def metadata(self,source):
        if source in ['favorita_csv','favorita_mongo']:
            meta=(self.csv if source=='favorita_csv' else self.mongo).metadata()
            return {'source':{**meta['source'],'id':source,'is_synthetic':False,'unit':'sales units / weight'},
                    'min_date':meta['min_date'],'max_date':meta['max_date'],'native_granularity':meta['source']['granularity'],
                    'granularities':['month'] if meta['source']['granularity']=='month' else ['day','week','month'],
                    'stores':meta['stores'],'families':meta['families'],'products':[],'categories':[],
                    'source_missing_values':meta.get('missing_values',{}),
                    'note':'Favorita is external historical family sales volume, not operational SKU demand or rupee revenue.'}
        if source!='pos':raise ValueError('Unknown demand data source')
        if self.db is None:raise HistoricalSourceUnavailable('Operational POS is not connected on this server. Use the operational API; no sample receipts will be substituted.')
        products=list(self.db['products'].find({}, {'name':1,'sku':1,'category':1,'quantity':1,'cost_price':1,'low_stock_threshold':1}).limit(10001))
        if len(products)>10000:raise ValueError('The POS catalogue exceeds the verified 10,000-product limit.')
        base=[{'$match':{'is_demo':{'$ne':True}}},{'$project':{'date':{'$convert':{'input':'$created_at','to':'date','onError':None,'onNull':None}}}}]
        stats=list(self.db['sales'].aggregate(base+[{'$group':{'_id':None,'first':{'$min':'$date'},'last':{'$max':'$date'},'receipts':{'$sum':1},'invalid_dates':{'$sum':{'$cond':[{'$eq':['$date',None]},1,0]}}}}],maxTimeMS=30000))
        s=stats[0] if stats else {};first,last=s.get('first'),s.get('last')
        def local(value):return value.replace(tzinfo=dt.timezone.utc).astimezone(INDIA).date().isoformat() if value and value.tzinfo is None else value.astimezone(INDIA).date().isoformat() if value else None
        return {'source':{'id':'pos','name':'Operational MongoDB POS receipts','collection':'sales','kind':'actual_pos','is_synthetic':False,'unit':'recorded units sold'},
                'min_date':local(first),'max_date':local(last),'native_granularity':'day','granularities':['day','week','month'],
                'products':[{'id':str(p['_id']),'name':p.get('name') or 'Unnamed','sku':p.get('sku') or '','category':p.get('category') or 'Uncategorised'} for p in products],
                'categories':sorted({p.get('category') or 'Uncategorised' for p in products}),'stores':[],'families':[],
                'source_missing_values':{'invalid_receipt_dates':s.get('invalid_dates',0)},'receipts':s.get('receipts',0),
                'note':'Observed recorded sales can be censored by stockouts. Missing product/date records are unknown unless the complete-ledger assumption is explicitly confirmed.'}

    def load(self,q):
        meta=self.metadata(q.source)
        if not meta['min_date']:raise InsufficientData('Insufficient historical data: no valid dated operational POS receipts are available.')
        start,end=bounds(q,meta)
        if q.source.startswith('favorita'):
            if q.product_id or q.category:raise ValueError('Favorita has store-family data, not operational products or categories.')
            if q.family and q.family not in meta['families']:raise ValueError('Select an existing Favorita family.')
            if q.store_nbr is not None and q.store_nbr not in [r['store_nbr'] for r in meta['stores']]:raise ValueError('Select an existing Favorita store.')
            cells=(1 if q.store_nbr else len(meta['stores']))*(1 if q.family else len(meta['families']))
            if q.source=='favorita_csv':points=self.csv_points(q,start,end,cells)
            else:points=self.mongo_points(q,start,end,cells)
            return {'metadata':meta,'points':points,'start':start,'end':end,'product':None,'expected_cells':cells}
        if q.store_nbr is not None or q.family:raise ValueError('Operational POS does not use Favorita store/family identifiers.')
        choices=meta['products'];ids=[p['id'] for p in choices if (not q.product_id or p['id']==q.product_id) and (not q.category or p['category']==q.category)]
        if q.product_id and q.product_id not in [p['id'] for p in choices]:raise ValueError('Select a product from the actual operational catalogue.')
        if q.category and q.category not in meta['categories']:raise ValueError('Select an existing operational category.')
        if q.product_id and q.category and q.product_id not in ids:raise ValueError('The selected product does not belong to the selected category.')
        product=None
        if q.product_id:
            # Match the stored ID without assuming ObjectId versus an imported string key.
            raw=list(self.db['products'].find({}, {'name':1,'sku':1,'category':1,'quantity':1,'cost_price':1,'low_stock_threshold':1}).limit(10001))
            product=next((p for p in raw if str(p['_id'])==q.product_id),None)
        points=self.pos_points(q,start,end,ids,choices)
        return {'metadata':meta,'points':points,'start':start,'end':end,'product':product,'expected_cells':None}

    def csv_points(self,q,start,end,cells):
        filters=['date>=?','date<=?'];args=[start.isoformat(),end.isoformat()]
        if q.store_nbr:filters.append('store_nbr=?');args.append(q.store_nbr)
        if q.family:filters.append('family=?');args.append(q.family)
        sql='''SELECT date,SUM(value) value,COUNT(*) cells,SUM(n-1) duplicates,SUM(invalid) invalid_values,SUM(n) records
               FROM (SELECT date,store_nbr,family,SUM(sales) value,COUNT(*) n,
                 SUM(CASE WHEN typeof(sales) NOT IN ('integer','real') OR sales<0 THEN 1 ELSE 0 END) invalid
                 FROM sales WHERE '''+' AND '.join(filters)+''' GROUP BY date,store_nbr,family)
               GROUP BY date ORDER BY date'''
        with closing(self.csv.engine.connect()) as c:rows=[dict(r) for r in c.execute(sql,args)]
        for r in rows:
            r['partial_value']=r['value'];r['value']=r['value'] if r['cells']==cells and not r['invalid_values'] else None
        return rows

    def mongo_points(self,q,start,end,cells):
        from favorita_history import normalize
        meta=self.mongo.metadata();params=normalize({'start_date':start.isoformat(),'end_date':end.isoformat(),'family':q.family,'store_nbr':q.store_nbr},meta)
        pipeline=self.mongo.pipeline(params)+[
            {'$group':{'_id':{'date':'$date','store':'$store_nbr','family':'$family'},'value':{'$sum':'$sales'},'n':{'$sum':1},'invalid':{'$sum':{'$cond':[{'$or':[{'$eq':['$sales',None]},{'$lt':['$sales',0]}]},1,0]}}}},
            {'$group':{'_id':'$_id.date','value':{'$sum':'$value'},'cells':{'$sum':1},'duplicates':{'$sum':{'$subtract':['$n',1]}},'invalid_values':{'$sum':'$invalid'},'records':{'$sum':'$n'}}},{'$sort':{'_id':1}}]
        rows=list(self.mongo.collection.aggregate(pipeline,allowDiskUse=True,maxTimeMS=60000))
        for r in rows:
            date=r.pop('_id');r['date']=date+'-01' if len(date)==7 else date;r['partial_value']=r['value']
            if r['cells']!=cells or r['invalid_values']:r['value']=None
        return rows

    def pos_points(self,q,start,end,ids,catalogue):
        beginning=dt.datetime.combine(start,dt.time.min,INDIA).astimezone(dt.timezone.utc)
        exclusive=dt.datetime.combine(end+dt.timedelta(days=1),dt.time.min,INDIA).astimezone(dt.timezone.utc)
        # Identity comes from persistent catalogue IDs; names are never used as joins.
        pipeline=[{'$match':{'is_demo':{'$ne':True}}},
                  {'$set':{'when':{'$convert':{'input':'$created_at','to':'date','onError':None,'onNull':None}}}},
                  {'$match':{'when':{'$gte':beginning,'$lt':exclusive}}},{'$unwind':'$items'},
                  {'$project':{'date':{'$dateToString':{'date':'$when','format':'%Y-%m-%d','timezone':'Asia/Kolkata'}},
                               'pid':{'$convert':{'input':{'$ifNull':['$items.product_id','$items.productId']},'to':'string','onError':'','onNull':''}},
                               'qty':{'$convert':{'input':'$items.qty','to':'double','onError':None,'onNull':None}}}}]
        if q.product_id or q.category:pipeline.append({'$match':{'pid':{'$in':ids}}})
        pipeline += [{'$group':{'_id':'$date','value':{'$sum':'$qty'},'records':{'$sum':1},'invalid_values':{'$sum':{'$cond':[{'$or':[{'$eq':['$qty',None]},{'$lt':['$qty',0]}]},1,0]}}}},{'$sort':{'_id':1}}]
        rows=list(self.db['sales'].aggregate(pipeline,allowDiskUse=True,maxTimeMS=30000))
        for r in rows:
            r['date']=r.pop('_id');r['partial_value']=r['value']
            if r['invalid_values']:r['value']=None
        return rows


def prepare_series(loaded,q):
    meta=loaded['metadata'];native=meta['native_granularity'];start,end=loaded['start'],loaded['end'];points=loaded['points']
    quality={'source_records':0,'duplicate_records':0,'invalid_dates':0,'invalid_sales':0,'incomplete_native_periods':0,
             'missing_native_periods':0,'confirmed_zero_filled_periods':0,'excluded_edge_periods':[]}
    indexed={}
    if native=='month' and q.granularity!='month':raise ValueError('Monthly source data cannot be disaggregated to daily or weekly observations.')
    too_long=(end.year-start.year)*12+end.month-start.month>600 if native=='month' else (end-start).days>10000
    if too_long:
        raise ValueError('Select at most 600 monthly or 10,000 daily source periods per run.')
    for p in points:
        quality['source_records']+=p.get('records',1);quality['duplicate_records']+=p.get('duplicates',0);quality['invalid_sales']+=p.get('invalid_values',0)
        try:date=parse_date(p['date']);date=date.replace(day=1) if native=='month' else date
        except (KeyError,ValueError,TypeError):quality['invalid_dates']+=1;continue
        value=finite(p.get('value'))
        if p.get('value') is not None and value is None:quality['invalid_sales']+=1
        if date in indexed:
            quality['duplicate_records']+=1
            value=value+indexed[date] if value is not None and indexed[date] is not None else None
        indexed[date]=value
    if quality['duplicate_records'] and q.duplicate_policy=='reject':
        raise InsufficientData('Duplicate source identities were detected. Review the source or explicitly choose additive duplicate aggregation; no duplicate records were silently discarded.',quality)
    sequence=[];current=start.replace(day=1) if native=='month' else start
    while current<=end:
        if q.source=='pos' and current>=dt.datetime.now(INDIA).date():
            indexed[current]=None
        elif current not in indexed:
            quality['missing_native_periods']+=1
            if q.source=='pos' and q.pos_zero_fill_confirmed:indexed[current]=0.;quality['confirmed_zero_filled_periods']+=1
        elif indexed[current] is None:quality['incomplete_native_periods']+=1
        sequence.append((current,indexed.get(current)));current=next_period(current,native)
    grouped={}
    for date,value in sequence:
        bucket=date if q.granularity=='day' else date-dt.timedelta(days=date.weekday()) if q.granularity=='week' else date.replace(day=1)
        grouped.setdefault(bucket,[]).append(value)
    rows=[]
    for bucket,values in sorted(grouped.items()):
        count=1 if native=='month' or q.granularity=='day' else 7 if q.granularity=='week' else calendar.monthrange(bucket.year,bucket.month)[1]
        full=len(values)==count
        if not full:
            quality['excluded_edge_periods'].append({'date':bucket.isoformat(),'reason':'Partial calendar period at selected boundary'});continue
        # Monthly stored totals do not prove that the first/last source month is complete.
        if native=='month' and bucket in [parse_date(meta['min_date']).replace(day=1),parse_date(meta['max_date']).replace(day=1)]:
            quality['excluded_edge_periods'].append({'date':bucket.isoformat(),'reason':'Boundary month completeness is not recorded by the monthly source'});continue
        value=finite(sum(values)) if all(v is not None for v in values) else None
        rows.append({'date':bucket.isoformat(),'value':value,'observed_native_periods':sum(v is not None for v in values),'expected_native_periods':count})
    # Do not start fitting from a backfilled value or silently end with an unknown target.
    while rows and rows[0]['value'] is None:quality['excluded_edge_periods'].append({'date':rows.pop(0)['date'],'reason':'Leading incomplete period'})
    while rows and rows[-1]['value'] is None:quality['excluded_edge_periods'].append({'date':rows.pop()['date'],'reason':'Trailing incomplete period'})
    quality['periods']=len(rows);quality['observed_periods']=sum(r['value'] is not None for r in rows);quality['unknown_periods']=len(rows)-quality['observed_periods']
    quality['observed_zero_periods']=sum(r['value']==0 for r in rows)
    b=outlier_bounds([r['value'] for r in rows]);outliers=[r for r in rows if r['value'] is not None and b and not b[0]<=r['value']<=b[1]]
    quality['outliers']={'count':len(outliers),'method':'Outside Q1 − 3×IQR to Q3 + 3×IQR; flat IQR series are not flagged. Inspection only, not test-data treatment.',
                         'examples':outliers[:20],'inspection_bounds':list(b) if b else None,'treatment':q.outlier_treatment}
    quality['missing_policy']='Unknown values remain gaps. Each training fold may use causal seasonal/last-value imputation; validation/test targets are never imputed.' if q.missing_policy=='causal' else 'Any unknown period blocks fitting.'
    quality['duplicate_policy']='Reject ambiguous duplicate source identities.' if q.duplicate_policy=='reject' else 'Explicit additive rule: sum all recorded rows sharing the native store-family-period identity.'
    quality['pos_zero_fill_confirmed']=q.pos_zero_fill_confirmed
    return rows,quality
