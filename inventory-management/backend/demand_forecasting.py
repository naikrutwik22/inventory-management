"""Real forecasting orchestration, provenance, run storage and stock decisions."""
import datetime as dt
import hashlib
import json
import math
import sqlite3
import threading
import uuid
from collections import OrderedDict
from pathlib import Path
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,FiniteFloat
from pymongo.errors import PyMongoError
from business_analytics import number,INDIA
from demand_data import DemandSources,prepare_series
from demand_models import evaluate_series,InsufficientData,VERSION


class ForecastRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    source:Literal['favorita_csv','favorita_mongo','pos']
    granularity:Literal['day','week','month']='day'
    horizon:int=Field(default=14,ge=1,le=90)
    start_date:str=Field(default='',max_length=10)
    end_date:str=Field(default='',max_length=10)
    store_nbr:int|None=Field(default=None,ge=1,le=10000)
    family:str=Field(default='',max_length=100)
    product_id:str=Field(default='',max_length=120)
    category:str=Field(default='',max_length=150)
    missing_policy:Literal['causal','strict']='causal'
    duplicate_policy:Literal['reject','sum']='reject'
    outlier_treatment:Literal['preserve','cap_iqr']='preserve'
    pos_zero_fill_confirmed:bool=False
    validation_folds:int=Field(default=3,ge=1,le=5)
    selection_metric:Literal['mae','rmse']='mae'
    save_run:bool=True
    lead_time_days:int|None=Field(default=None,ge=1,le=90)
    review_days:int=Field(default=7,ge=0,le=30)
    safety_stock_units:FiniteFloat|None=Field(default=None,ge=0,le=1000000)
    on_order_units:FiniteFloat=Field(default=0,ge=0,le=1000000)
    reserved_units:FiniteFloat=Field(default=0,ge=0,le=1000000)
    order_multiple:int=Field(default=1,ge=1,le=10000)


class ForecastRunStore:
    def __init__(self,db=None,path=None):
        self.db=db;self.path=Path(path) if path else Path(__file__).parent/'.analytics-cache/demand-forecast-runs.sqlite3'

    def connect(self):
        self.path.parent.mkdir(parents=True,exist_ok=True);c=sqlite3.connect(self.path,timeout=15)
        c.execute('CREATE TABLE IF NOT EXISTS forecast_runs(id TEXT PRIMARY KEY,created TEXT NOT NULL,report TEXT NOT NULL)');return c

    def save(self,report):
        storage='local' if report['source']['id']=='favorita_csv' else 'mongo'
        report['persistence']={'state':'saved','storage':storage,'collection':'demand_forecast_runs' if storage=='mongo' else 'local forecast run SQLite','id':report['id']}
        try:
            if storage=='local':
                c=self.connect()
                try:
                    with c:c.execute('INSERT INTO forecast_runs VALUES(?,?,?)',(report['id'],report['created_at'],json.dumps(report,allow_nan=False)))
                finally:c.close()
            elif self.db is not None:self.db['demand_forecast_runs'].insert_one({'_id':report['id'],'created_at':report['created_at'],'report':report})
            else:raise RuntimeError('MongoDB is not configured for forecast-run storage.')
        except (PyMongoError,sqlite3.Error,OSError,RuntimeError):
            report['persistence']['state']='failed'
            report['persistence']['message']='Forecast calculated, but run persistence is unavailable. No operational records were modified and no alternate storage was silently used.'

    def get(self,run_id,storage):
        if storage=='local':
            c=self.connect()
            try:row=c.execute('SELECT report FROM forecast_runs WHERE id=?',(run_id,)).fetchone()
            finally:c.close()
            return json.loads(row[0]) if row else None
        if self.db is None:raise RuntimeError('MongoDB run storage is not connected.')
        doc=self.db['demand_forecast_runs'].find_one({'_id':run_id});return doc['report'] if doc else None

    def recent(self,storage):
        if storage=='local':
            c=self.connect()
            try:docs=[json.loads(r[0]) for r in c.execute('SELECT report FROM forecast_runs ORDER BY created DESC LIMIT 20')]
            finally:c.close()
        else:
            if self.db is None:raise RuntimeError('MongoDB run storage is not connected.')
            docs=[r['report'] for r in self.db['demand_forecast_runs'].find({}, {'report':1}).sort('created_at',-1).limit(20)]
        return [{'id':r['id'],'created_at':r['created_at'],'entity':r['entity'],'source':r['source'],'model':r['selected_label'],'horizon':r['horizon'],'granularity':r['granularity']} for r in docs]


def restocking(q,product,forecast):
    if q.source!='pos':return {'available':False,'reason':'Favorita family volume has no operational SKU stock, cost or reorder mapping. No purchase recommendation can be generated from it.'}
    if not q.product_id or not product:return {'available':False,'reason':'Select one actual operational product. Store/category forecasts cannot be allocated to individual SKUs.'}
    if q.granularity!='day':return {'available':False,'reason':'Daily product forecasts are required for day-based lead-time coverage; monthly totals are not disaggregated.'}
    if forecast[0]['date']!=dt.datetime.now(INDIA).date().isoformat():return {'available':False,'reason':'The forecast does not begin today. Historical or stale forecasts cannot be combined with current stock to recommend a current purchase.'}
    if q.lead_time_days is None or q.safety_stock_units is None:return {'available':False,'reason':'Enter supplier lead time and an explicit safety-stock quantity, including zero if intended. These assumptions are not guessed.'}
    coverage=q.lead_time_days+q.review_days
    if coverage>len(forecast):return {'available':False,'reason':f'The forecast horizon must cover lead time + review period ({coverage} days). No demand was extrapolated.'}
    stock=number(product.get('quantity'));cost=number(product.get('cost_price'))
    if stock is None:return {'available':False,'reason':'The product has no valid current stock quantity.'}
    demand=sum(r['prediction'] for r in forecast[:coverage]);position=float(stock)+q.on_order_units-q.reserved_units
    gap=max(0.,demand+q.safety_stock_units-position);quantity=math.ceil(gap/q.order_multiple)*q.order_multiple
    return {'available':True,'product_id':str(product['_id']),'sku':product.get('sku',''),'name':product.get('name',''),
            'current_stock':float(stock),'on_order_units':q.on_order_units,'reserved_units':q.reserved_units,'inventory_position':position,
            'lead_time_days':q.lead_time_days,'review_days':q.review_days,'coverage_days':coverage,'forecast_coverage_demand':demand,
            'safety_stock_units':q.safety_stock_units,'target_units':demand+q.safety_stock_units,'suggested_purchase_qty':quantity,
            'order_multiple':q.order_multiple,'estimated_purchase_cost':round(quantity*float(cost),2) if cost is not None else None,
            'rule':'Purchase = ceil(max(0, forecast demand during lead + review days + explicit safety stock − (stock + on order − reserved)) / order multiple) × order multiple.',
            'note':'Advisory only. No purchase order or stock write occurs. On-order/reserved quantities and lead/safety assumptions are entered by the user, not verified purchase-order records.'}


class DemandForecasting:
    def __init__(self,db=None,sources=None,run_store=None):
        self.sources=sources or DemandSources(db);self.store=run_store or ForecastRunStore(db)
        self.cache=OrderedDict();self.lock=threading.Lock()

    def run(self,q):
        if q.granularity=='month' and q.horizon>12:raise ValueError('Monthly horizons are limited to 1–12 months.')
        if q.granularity=='week' and q.horizon>26:raise ValueError('Weekly horizons are limited to 1–26 weeks.')
        if q.source!='pos' and q.pos_zero_fill_confirmed:raise ValueError('POS ledger confirmation cannot zero-fill Favorita missing observations.')
        loaded=self.sources.load(q)
        rows,quality=prepare_series(loaded,q)
        if not rows:raise InsufficientData('Insufficient historical data: no complete calendar periods remain after preprocessing.',quality)
        fingerprint=hashlib.sha256(json.dumps({'version':VERSION,'request':q.model_dump(exclude={'save_run'}),'series':rows,'quality':quality,'product':loaded['product'],'source':loaded['metadata']['source']},sort_keys=True,default=str,allow_nan=False).encode()).hexdigest()
        with self.lock:cached=self.cache.get(fingerprint)
        if cached is not None and (not q.save_run or cached['persistence']['state']=='saved'):
            return {**cached,'cached':True,'data_checked_at':dt.datetime.now(dt.timezone.utc).isoformat()}
        try:report=evaluate_series(rows,q.granularity,q.horizon,q.validation_folds,q.selection_metric,q.outlier_treatment,q.missing_policy)
        except InsufficientData as exc:
            exc.details={'quality':quality,**exc.details};raise
        source=loaded['metadata']['source'];product=loaded['product']
        entity=({'label':(q.family or 'All families')+' · '+('store '+str(q.store_nbr) if q.store_nbr else 'all stores'),'store_nbr':q.store_nbr,'family':q.family}
                if q.source.startswith('favorita') else {'label':product.get('name','Product') if product else q.category or 'Whole-store recorded demand','product_id':q.product_id,'category':q.category})
        report.update({'id':uuid.uuid4().hex,'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'source':source,'entity':entity,
                       'granularity':q.granularity,'horizon':q.horizon,'unit':source['unit']+' / '+q.granularity,
                       'request':q.model_dump(),'series':rows,'quality':quality,'fingerprint':fingerprint,'cached':False,
                       'data_range':{'source_start':loaded['metadata']['min_date'],'source_end':loaded['metadata']['max_date'],'usable_start':rows[0]['date'],'usable_end':rows[-1]['date']},
                       'source_quality':loaded['metadata'].get('source_missing_values',{}),
                       'persistence':{'state':'not_requested','storage':None},'restocking':restocking(q,product,report['future'])})
        selected=next(m for m in report['models'] if m['model']==report['selected_model'])
        baseline=next(m for m in report['models'] if m['model']=='naive')
        report['selected_test']=selected['test'];report['forecast_total']=sum(r['prediction'] for r in report['future'])
        for model in report['models']:
            model.update({'evaluation_horizon':q.horizon,'granularity':q.granularity,'unit':report['unit'],'entity':entity,
                          'test_training_start':report['split']['final_test_training_start'],'test_training_end':report['split']['final_test_training_calendar_end'],
                          'test_start':report['split']['test_start'],'test_end':report['split']['test_calendar_end']})
        report['notes'].append(loaded['metadata']['note'])
        if selected['test']['mae']>baseline['test']['mae']:report['notes'].append('The validation-selected model did not beat naive on the untouched final test. This result is reported without selecting a replacement using test data.')
        if selected['test']['observations']<7:report['notes'].append('Fewer than seven final-test observations are available at this horizon; these error estimates are limited evidence of future reliability.')
        if source['id'].startswith('favorita'):report['notes'].append('Historical forecasting experiment: future dates follow the selected historical cutoff, not today. This is not a current store-demand prediction.')
        if quality['unknown_periods']:report['notes'].append(f"{quality['unknown_periods']} calendar periods remain unknown; gaps are not treated as zero demand.")
        if q.source=='pos' and not q.pos_zero_fill_confirmed:report['notes'].append('Only product/date periods with recorded receipt lines are observed. Sparse POS history may be insufficient without a verified complete-ledger assumption.')
        # Ensure no invalid floating-point output escapes into JSON or persistence.
        json.dumps(report,allow_nan=False)
        if q.save_run:self.store.save(report)
        with self.lock:
            self.cache[fingerprint]=report
            if len(self.cache)>16:self.cache.popitem(last=False)
        return report
