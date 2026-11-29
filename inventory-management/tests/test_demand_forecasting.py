"""Time ordering, actual error arithmetic, data quality, source isolation and stock rules."""
import copy,csv,datetime as dt,io,json,math,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import MagicMock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pymongo.errors import ConfigurationError
from demand_models import metrics,fit_predict,evaluate_series,InsufficientData,next_period
from demand_data import prepare_series,DemandSources
from demand_forecasting import ForecastRequest,DemandForecasting,ForecastRunStore,restocking
from demand_routes import create_demand_router
from favorita_history import CsvHistoryRepository
import test_favorita_explorer as csv_fixtures
from business_analytics import INDIA


def series(n=210,start=dt.date(2025,1,1),frequency='day',function=lambda i:10+(i%7)*3):
    rows=[]
    for i in range(n):rows.append({'date':start.isoformat(),'value':float(function(i))});start=next_period(start,frequency)
    return rows


def loaded(rows,native='day',source='favorita_csv',product=None):
    return {'metadata':{'source':{'id':source,'name':'Hand-checkable test fixture','unit':'units','is_synthetic':False},
                         'native_granularity':native,'min_date':rows[0]['date'],'max_date':rows[-1]['date'],
                         'note':'Fixture only; not production sales.'},
            'points':[{'date':r['date'],'value':r['value']} for r in rows],
            'start':dt.date.fromisoformat(rows[0]['date']),'end':dt.date.fromisoformat(rows[-1]['date']), 'product':product}


class Sources:
    def __init__(self,data):self.data=data
    def load(self,q):return copy.deepcopy(self.data)
    def metadata(self,source):return self.data['metadata']


class DemandModels(unittest.TestCase):
    def test_mae_rmse_exact_heldout_arithmetic_and_unknown_not_zero(self):
        r=metrics([1,3,None],[2,7,100]);self.assertEqual(r['mae'],2.5);self.assertEqual(r['rmse'],math.sqrt(8.5));self.assertEqual(r['observations'],2)
        with self.assertRaises(ValueError):metrics([1],[1,2])
    def test_naive_and_moving_averages_fixed_origin(self):
        y=[1.,2.,3.,4.,5.,6.,7.,8.]
        self.assertEqual(fit_predict(y,3,'naive',7)[0],[8]*3)
        self.assertEqual(fit_predict(y,3,'ma_3',7)[0],[7]*3)
        self.assertEqual(fit_predict(y,2,'ma_5',7)[0],[6]*2)
        self.assertEqual(fit_predict(y,2,'ma_7',7)[0],[5]*2)
    def test_seasonal_naive_requires_history_and_repeats_calendar_cycle(self):
        with self.assertRaises(InsufficientData):fit_predict([1]*13,7,'seasonal_naive',7)
        self.assertEqual(fit_predict([1,2,3,4,5,6,7]*3,9,'seasonal_naive',7)[0],[1,2,3,4,5,6,7,1,2])
    def test_holt_fits_linear_trend_instead_of_inventing_future(self):
        r=evaluate_series(series(function=lambda i:2*i+10),'day',14)
        self.assertEqual(r['selected_model'],'holt');self.assertAlmostEqual(r['selected_model']=='holt' and r['models'][-1]['test']['mae'],0)
        self.assertAlmostEqual(r['future'][0]['prediction'],430);self.assertEqual(r['fitted_parameters']['phi'],1)
    def test_smoothing_parameters_are_estimated_and_finite(self):
        pred,p=fit_predict([10,11,9,15,16,14,20]*10,14,'ses',7);self.assertTrue(0<p['alpha']<=1);self.assertGreaterEqual(p['training_sse'],0);self.assertEqual(len(pred),14)
        pred,p=fit_predict([100-2*i for i in range(40)],30,'holt',7);self.assertTrue(all(v>=0 for v in pred));self.assertGreater(p['negative_predictions_clipped'],0)
    def test_same_horizon_and_targets_for_every_model(self):
        for h in [7,14,30]:
            r=evaluate_series(series(),'day',h)
            self.assertEqual(len(r['future']),h);self.assertEqual(len(r['holdout']),h)
            for m in r['models']:
                self.assertEqual(m['test']['observations'],h)
                self.assertTrue(all(f['horizon']==h for f in m['validation_folds']))
                actual=[p['actual'] for p in r['holdout']];pred=[p['predictions'][m['model']] for p in r['holdout']]
                self.assertAlmostEqual(m['test']['mae'],metrics(actual,pred)['mae']);self.assertAlmostEqual(m['test']['rmse'],metrics(actual,pred)['rmse'])
    def test_future_test_mutation_cannot_change_selection_or_test_predictions(self):
        y=series();a=evaluate_series(y,'day',14);changed=copy.deepcopy(y)
        for p in changed[-14:]:p['value']+=10000
        b=evaluate_series(changed,'day',14)
        self.assertEqual(a['selected_model'],b['selected_model'])
        self.assertEqual([m['validation'] for m in a['models']],[m['validation'] for m in b['models']])
        self.assertEqual([p['predictions'] for p in a['holdout']],[p['predictions'] for p in b['holdout']])
        self.assertNotEqual(a['models'][0]['test']['mae'],b['models'][0]['test']['mae'])
    def test_optional_outlier_capping_never_looks_at_test(self):
        a=series();b=copy.deepcopy(a);b[-1]['value']=1000000
        x=evaluate_series(a,'day',14,treatment='cap_iqr');y=evaluate_series(b,'day',14,treatment='cap_iqr')
        self.assertEqual([m['test_parameters'] for m in x['models']],[m['test_parameters'] for m in y['models']])
    def test_unknown_targets_excluded_on_identical_mask(self):
        y=series();y[-3]['value']=None;r=evaluate_series(y,'day',14)
        self.assertTrue(all(m['test']['observations']==13 for m in r['models']))
        with self.assertRaises(InsufficientData):evaluate_series(y,'day',14,missing_policy='strict')
    def test_insufficient_history_and_zero_sales_not_invented(self):
        with self.assertRaises(InsufficientData):evaluate_series(series(30),'day',14)
        r=evaluate_series(series(function=lambda i:0),'day',7);self.assertEqual(r['selected_model'],'naive');self.assertTrue(all(v['prediction']==0 for v in r['future']));self.assertEqual(r['models'][0]['test']['mae'],0)
    def test_no_arbitrary_prediction_intervals(self):
        r=evaluate_series(series(),'day',7);self.assertIn('not been statistically quantified',r['uncertainty']);self.assertTrue(all(p['lower'] is None and p['upper'] is None for p in r['future']))
    def test_monthly_rollover_seasonality_and_missing_validation_blocks(self):
        y=series(55,dt.date(2013,1,1),'month',lambda i:100+i%12);y[47]['value']=None;r=evaluate_series(y,'month',3)
        self.assertEqual(r['future'][0]['date'],'2017-08-01');self.assertTrue(r['skipped_validation_blocks']);self.assertTrue(any(m['model']=='seasonal_naive' for m in r['models']))


class Preparation(unittest.TestCase):
    def q(self,**kw):return ForecastRequest(source='favorita_csv',**kw)
    def test_real_zero_is_kept_missing_day_is_unknown(self):
        data=loaded(series(90,function=lambda i:0));del data['points'][10];rows,q=prepare_series(data,self.q());self.assertEqual(rows[10]['value'],None);self.assertEqual(rows[11]['value'],0);self.assertEqual(q['missing_native_periods'],1)
    def test_duplicate_default_reject_explicit_sum_and_invalid_dates(self):
        data=loaded(series(90));data['points'].append(data['points'][1].copy());data['points'].append({'date':'invalid','value':7})
        with self.assertRaises(InsufficientData):prepare_series(data,self.q())
        rows,q=prepare_series(data,self.q(duplicate_policy='sum'));self.assertEqual(q['duplicate_records'],1);self.assertEqual(q['invalid_dates'],1);self.assertEqual(rows[1]['value'],26)
    def test_incomplete_aggregate_is_never_zero_or_partial_sum(self):
        data=loaded(series(90));data['points'][4].update(value=None,partial_value=123,cells=1);rows,q=prepare_series(data,self.q());self.assertIsNone(rows[4]['value']);self.assertEqual(q['incomplete_native_periods'],1)
    def test_partial_months_excluded_and_missing_day_invalidates_month_total(self):
        data=loaded(series(105,dt.date(2025,1,1),function=lambda i:1));del data['points'][45];rows,q=prepare_series(data,self.q(granularity='month',horizon=1))
        self.assertEqual(rows[0]['value'],31);self.assertIsNone(rows[1]['value']);self.assertEqual(rows[2]['value'],31);self.assertEqual(q['excluded_edge_periods'][0]['date'],'2025-04-01')
    def test_weekly_aggregation_drops_partial_calendar_edges(self):
        rows,q=prepare_series(loaded(series(30,dt.date(2025,1,1),function=lambda i:1)),self.q(granularity='week'))
        self.assertEqual(rows[0]['date'],'2025-01-06');self.assertTrue(all(r['value']==7 for r in rows));self.assertEqual(len(q['excluded_edge_periods']),2)
    def test_invalid_values_never_become_zero_sales(self):
        data=loaded(series(90));data['points'][5]['value']=-1;data['points'][6]['value']=float('nan');rows,q=prepare_series(data,self.q());self.assertEqual(q['invalid_sales'],2);self.assertIsNone(rows[5]['value']);self.assertIsNone(rows[6]['value'])
    def test_pos_zero_fill_requires_explicit_confirmation(self):
        data=loaded(series(90),source='pos');del data['points'][10]
        a,qa=prepare_series(data,ForecastRequest(source='pos'));b,qb=prepare_series(data,ForecastRequest(source='pos',pos_zero_fill_confirmed=True))
        self.assertIsNone(a[10]['value']);self.assertEqual(b[10]['value'],0);self.assertEqual(qb['confirmed_zero_filled_periods'],1)
    def test_today_is_not_a_complete_training_day(self):
        today=dt.datetime.now(INDIA).date();data=loaded(series(90,today-dt.timedelta(days=89)),source='pos');rows,q=prepare_series(data,ForecastRequest(source='pos'))
        self.assertEqual(rows[-1]['date'],(today-dt.timedelta(days=1)).isoformat());self.assertEqual(q['excluded_edge_periods'][-1]['reason'],'Trailing incomplete period')
    def test_missing_monthly_completeness_drops_native_boundaries(self):
        data=loaded(series(36,dt.date(2020,1,1),'month'),native='month');rows,q=prepare_series(data,self.q(granularity='month',horizon=3));self.assertEqual(len(rows),34);self.assertEqual(len(q['excluded_edge_periods']),2)


class ForecastService(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.store=ForecastRunStore(path=Path(self.temp.name)/'runs.sqlite3');self.service=DemandForecasting(sources=Sources(loaded(series())),run_store=self.store)
        app=FastAPI();app.include_router(create_demand_router(service=self.service));self.client=TestClient(app)
    def tearDown(self):self.temp.cleanup()
    def test_run_saved_reloaded_exported_and_metrics_reproducible(self):
        r=self.client.post('/forecast/run',json={'source':'favorita_csv','horizon':7});self.assertEqual(r.status_code,200);d=r.json();self.assertEqual(d['persistence']['state'],'saved')
        self.assertEqual(self.client.get('/forecast/runs/'+d['id']).json()['fingerprint'],d['fingerprint']);self.assertEqual(len(self.client.get('/forecast/runs').json()),1)
        exported=self.client.get('/forecast/runs/'+d['id']+'/export.csv');rows=list(csv.DictReader(io.StringIO(exported.text)));self.assertEqual(len(rows),7);self.assertTrue(all(r['source']=='favorita_csv' for r in rows))
        self.assertEqual(len(list(csv.DictReader(io.StringIO(self.client.get('/forecast/runs/'+d['id']+'/export.csv?kind=models').text)))),7)
    def test_cache_checks_content_and_request_horizon(self):
        a=self.service.run(ForecastRequest(source='favorita_csv',horizon=7));b=self.service.run(ForecastRequest(source='favorita_csv',horizon=7));self.assertTrue(b['cached']);self.assertEqual(a['id'],b['id'])
        self.service.sources.data['points'][-1]['value']+=1;c=self.service.run(ForecastRequest(source='favorita_csv',horizon=7));self.assertNotEqual(c['fingerprint'],a['fingerprint'])
    def test_no_synthetic_fallback_and_favorita_no_restock_mapping(self):
        r=self.service.run(ForecastRequest(source='favorita_csv',horizon=7));self.assertFalse(r['source']['is_synthetic']);self.assertFalse(r['restocking']['available']);self.assertIn('no operational SKU',r['restocking']['reason'])
    def test_bad_horizons_sources_and_unknown_fields_rejected(self):
        for q in [{'source':'demo'},{'source':'favorita_csv','horizon':0},{'source':'favorita_csv','granularity':'month','horizon':30},{'source':'favorita_csv','granularity':'week','horizon':90},{'source':'favorita_csv','pos_zero_fill_confirmed':True},{'source':'favorita_csv','collection':'products'}]:
            with self.subTest(q=q):self.assertEqual(self.client.post('/forecast/run',json=q).status_code,422)
        self.assertEqual(self.client.get('/forecast/runs/../../../secrets').status_code,404)
    def test_insufficient_data_diagnostic_schema(self):
        self.service.sources=Sources(loaded(series(20)));r=self.client.post('/forecast/run',json={'source':'favorita_csv','horizon':14});self.assertEqual(r.status_code,422);self.assertEqual(r.json()['detail']['code'],'insufficient_history');self.assertIn('quality',r.json()['detail']['details'])
    def test_mongo_failure_is_sanitized(self):
        db=MagicMock();db.__getitem__.return_value.find_one.side_effect=ConfigurationError('secret-db-URI');app=FastAPI();app.include_router(create_demand_router(db));c=TestClient(app)
        r=c.get('/forecast/metadata?source=favorita_mongo');self.assertEqual(r.status_code,503);self.assertNotIn('secret-db',r.text)
    def test_monthly_database_never_disaggregated_to_days(self):
        sources=DemandSources();sources.mongo=MagicMock();sources.mongo.metadata.return_value={'source':{'granularity':'month','name':'Monthly fixture'},'min_date':'2020-01-01','max_date':'2022-12-31','stores':[{'store_nbr':1}],'families':['FOOD']}
        with self.assertRaisesRegex(ValueError,'monthly forecasts only'):sources.load(ForecastRequest(source='favorita_mongo',granularity='day'))
    def test_mongodb_run_storage_is_separate_from_source_collections(self):
        db=MagicMock();store=ForecastRunStore(db=db,path=Path(self.temp.name)/'unused.sqlite');report={'id':'abc','created_at':'2026-11-23','source':{'id':'pos'}};store.save(report)
        db.__getitem__.assert_called_once_with('demand_forecast_runs');self.assertEqual(report['persistence']['storage'],'mongo');db.__getitem__.return_value.insert_one.assert_called_once()
    def test_run_storage_failure_is_visible_and_does_not_replace_data(self):
        db=MagicMock();db.__getitem__.return_value.insert_one.side_effect=ConfigurationError('secret');store=ForecastRunStore(db=db);r={'id':'x','created_at':'now','source':{'id':'pos'}};store.save(r);self.assertEqual(r['persistence']['state'],'failed');self.assertIn('no alternate storage',r['persistence']['message'])


class Restocking(unittest.TestCase):
    def setUp(self):
        self.product={'_id':'p1','name':'Rice','sku':'R1','quantity':5,'cost_price':10};today=dt.datetime.now(INDIA).date();self.forecast=[{'date':(today+dt.timedelta(days=i)).isoformat(),'prediction':2.5} for i in range(14)]
        self.q=ForecastRequest(source='pos',product_id='p1',horizon=14,lead_time_days=3,review_days=4,safety_stock_units=2,on_order_units=3,reserved_units=1,order_multiple=4)
    def test_coverage_position_pack_rounding_and_actual_cost(self):
        original=copy.deepcopy(self.product);r=restocking(self.q,self.product,self.forecast);self.assertTrue(r['available']);self.assertEqual(r['inventory_position'],7);self.assertEqual(r['forecast_coverage_demand'],17.5);self.assertEqual(r['suggested_purchase_qty'],16);self.assertEqual(r['estimated_purchase_cost'],160);self.assertEqual(original,self.product)
    def test_missing_inputs_stock_and_cost_remain_unavailable(self):
        self.assertFalse(restocking(self.q.model_copy(update={'lead_time_days':None}),self.product,self.forecast)['available'])
        self.assertFalse(restocking(self.q,{**self.product,'quantity':None},self.forecast)['available'])
        r=restocking(self.q,{**self.product,'cost_price':None},self.forecast);self.assertIsNone(r['estimated_purchase_cost'])
    def test_insufficient_horizon_stale_history_or_nonproduct_cannot_recommend(self):
        for q in [self.q.model_copy(update={'lead_time_days':20}),self.q.model_copy(update={'source':'favorita_csv'}),self.q.model_copy(update={'product_id':''}),self.q.model_copy(update={'granularity':'month'})]:self.assertFalse(restocking(q,self.product,self.forecast)['available'])
        old=[{**p,'date':'2017-01-01'} for p in self.forecast];self.assertFalse(restocking(self.q,self.product,old)['available'])
    def test_excess_available_stock_never_creates_a_purchase(self):
        r=restocking(self.q,{**self.product,'quantity':1000},self.forecast);self.assertEqual(r['suggested_purchase_qty'],0)


class SourceAdapters(unittest.TestCase):
    def test_original_csv_cell_completeness_and_exact_selection(self):
        fixture=csv_fixtures.TestFavoritaExplorer(methodName='test_exact_totals_and_no_join_multiplication');fixture.setUp()
        try:
            source=DemandSources(csv_repository=CsvHistoryRepository(fixture.engine));data=source.load(ForecastRequest(source='favorita_csv',store_nbr=1,family='GROCERY I',start_date='2017-01-01',end_date='2017-01-02'))
            self.assertEqual([r['value'] for r in data['points']],[40,60]);self.assertEqual(data['expected_cells'],1)
            missing_store=source.load(ForecastRequest(source='favorita_csv',family='GROCERY I',start_date='2017-01-01',end_date='2017-01-02'))
            self.assertTrue(all(r['value'] is None for r in missing_store['points']));self.assertEqual(missing_store['expected_cells'],2)
            with self.assertRaises(ValueError):source.load(ForecastRequest(source='favorita_csv',family="' OR 1=1 --"))
        finally:fixture.tearDown()
    def test_actual_pos_adapter_full_fitting_and_read_only_inventory_inputs(self):
        last=dt.datetime.now(INDIA).date()-dt.timedelta(days=1);rows=series(100,last-dt.timedelta(days=99));product={'_id':'p1','name':'Actual fixture rice','sku':'R1','category':'Food','quantity':5,'cost_price':8,'pack_size':'500 g'}
        class Cursor(list):
            def limit(self,n):return self[:n]
        class Products:
            def find(self,*args):return Cursor([product])
        class Sales:
            pipelines=[]
            def aggregate(self,pipeline,**kwargs):
                self.pipelines.append(pipeline)
                if 'first' in pipeline[-1].get('$group',{}):return [{'first':dt.datetime.combine(dt.date.fromisoformat(rows[0]['date']),dt.time(12)),'last':dt.datetime.combine(last,dt.time(12)),'receipts':100,'invalid_dates':0}]
                return [{'_id':r['date'],'value':r['value'],'records':1,'invalid_values':0} for r in rows]
        sales=Sales()
        class DB:
            def __getitem__(self,name):return {'products':Products(),'sales':sales}[name]
        original=copy.deepcopy(product);s=DemandForecasting(db=DB());r=s.run(ForecastRequest(source='pos',product_id='p1',horizon=7,lead_time_days=2,review_days=2,safety_stock_units=0,save_run=False))
        self.assertEqual(r['source']['id'],'pos');self.assertEqual(r['entity']['product_id'],'p1');self.assertTrue(r['restocking']['available']);self.assertEqual(r['restocking']['current_stock'],5);self.assertEqual(product,original)
        query=sales.pipelines[-1];self.assertEqual(query[0],{'$match':{'is_demo':{'$ne':True}}});self.assertTrue(any(stage.get('$match',{}).get('pid')=={'$in':['p1']} for stage in query));self.assertEqual(query[3],{'$unwind':'$items'})
        self.assertIn('Asia/Kolkata',json.dumps(query,default=str));self.assertEqual(r['split']['test_observations'],7)
    def test_regular_calendar_guard_prevents_compressing_unknown_dates(self):
        y=series();del y[10]
        with self.assertRaisesRegex(ValueError,'regular calendar'):evaluate_series(y,'day',7)


if __name__=='__main__':unittest.main()
