"""Part B: hand-checkable calculations, API contract, monthly limits, safe imports."""
import csv,datetime as dt,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
import test_favorita_explorer as fixtures
from favorita_history import CsvHistoryRepository,HistoricalExplorer,metadata_result,normalize
from favorita_history_routes import create_history_router
from favorita_mongo import MongoHistoryRepository
from import_favorita_daily import source_rows,import_daily
from fastapi import FastAPI
from fastapi.testclient import TestClient

class TestHistoricalExplorer(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.TestFavoritaExplorer();self.fixture.setUp();self.repo=CsvHistoryRepository(self.fixture.engine);self.service=HistoricalExplorer(self.repo)
    def tearDown(self):self.fixture.tearDown()
    def test_metadata_uses_actual_periods(self):
        m=self.service.metadata();self.assertEqual(m['total_records'],8);self.assertEqual(m['years'],['2016','2017']);self.assertEqual(m['months_by_year'],{'2016':[1],'2017':[1,2]});self.assertEqual(m['max_date'],'2017-02-01');self.assertFalse(m['source']['is_synthetic'])
    def test_full_summary_and_average(self):
        d=self.service.summary({});s=d['summary'];self.assertEqual((s['records'],s['sales'],s['stores'],s['families']),(8,185,2,2));self.assertEqual(s['average_sales_per_record'],185/8);self.assertAlmostEqual(sum(r['share_pct'] for r in d['families']),100);self.assertEqual(sum(r['sales'] for r in d['trends']),185)
    def test_boundaries_and_multiple_years(self):
        for date,expected in [('2016-01-01',10),('2017-01-01',60),('2017-02-01',5)]:
            with self.subTest(date=date):self.assertEqual(self.service.summary({'start_date':date,'end_date':date})['summary']['sales'],expected)
        self.assertEqual(self.service.summary({'year':'2017'})['summary']['sales'],155)
        self.assertEqual(self.service.summary({'month':'1'})['summary']['sales'],180)
    def test_combined_filters_and_metadata(self):
        d=self.service.summary({'year':'2017','store_nbr':'1','family':'GROCERY I','onpromotion':'yes'});self.assertEqual(d['summary']['sales'],100);self.assertEqual(d['summary']['records'],2);self.assertEqual(d['selected_stores'][0]['city'],'Quito')
        self.assertEqual(self.service.summary({'store_nbr':'1,2'})['summary']['records'],8)
    def test_promotion_counts_totals_and_trends(self):
        d=self.service.summary({});self.assertEqual(d['summary']['promotion_count'],7);self.assertEqual(sum(r['records'] for r in d['promotions']),8);self.assertEqual(sum(r['sales'] for r in d['promotion_trends']),185);self.assertEqual(self.service.summary({'onpromotion':'no'})['summary']['sales'],60);self.assertEqual(self.service.summary({'onpromotion':'yes'})['summary']['sales'],125)
    def test_search_is_literal_including_locations(self):
        self.assertEqual(self.service.summary({'search':'quItO'})['summary']['sales'],135)
        for term in ['%',"' OR 1=1 --",'_']:
            self.assertEqual(self.service.records({'search':term})['total'],0)
    def test_pagination_last_page_sizes_stable_sort(self):
        q={'sort_by':'sales','order':'asc','limit':3};a=self.service.records(q);b=self.service.records({**q,'page':2});last=self.service.records({**q,'page':999});self.assertEqual(a['rows'][0]['sales'],0);self.assertEqual(len(last['rows']),2);self.assertEqual(last['page'],3);self.assertFalse({r['source_id'] for r in a['rows']}&{r['source_id'] for r in b['rows']})
        for size in [25,50,100]:self.assertEqual(self.service.records({'limit':size})['limit'],size)
        filtered=self.service.records({'family':'DAIRY','limit':2,'page':2});self.assertEqual(filtered['total'],4);self.assertEqual(len(filtered['rows']),2)
    def test_validation_and_injection_fields(self):
        for q in [{'start_date':'2015-12-31'},{'end_date':'2017-02-02'},{'start_date':'2017-02-01','end_date':'2017-01-01'},{'start_date':'2016-02-30'},{'year':2018},{'year':2016,'month':2},{'store_nbr':'999'},{'family':'unavailable'},{'onpromotion':'maybe'},{'limit':101},{'page':0},{'aggregation':'hour'},{'sort_by':'sales; DROP TABLE sales'},{'order':'drop'},{'search':'a'*151}]:
            with self.subTest(query=q),self.assertRaises(ValueError):self.service.summary(q)
    def test_empty_selection_and_zero_baseline(self):
        d=self.service.summary({'family':'DAIRY','year':'2016'});self.assertEqual(d['summary']['sales'],0);self.assertIsNone(d['summary']['average_sales_per_record']);self.assertEqual(d['records']['total'],0)
        comparison=self.service.compare('years',{'year_a':'2016','year_b':'2017','family':'DAIRY'});self.assertIsNone(comparison['change_pct']);self.assertEqual(comparison['difference'],55)
    def test_period_and_store_comparisons(self):
        d=self.service.compare('months',{'month_a':'2016-01','month_b':'2017-01'});self.assertEqual(d['a']['summary']['sales'],30);self.assertEqual(d['b']['summary']['sales'],150);self.assertEqual(d['change_pct'],400)
        d=self.service.compare('stores',{'store_a':1,'store_b':2,'year':'2017'});self.assertEqual(d['a']['summary']['sales'],105);self.assertEqual(d['b']['summary']['sales'],50)
        self.assertTrue(self.service.compare('years',{'year_a':'2016','year_b':'2017'})['b']['partial_period'])
    def test_csv_exports_all_filtered_rows_despite_page(self):
        q={'year':'2017','limit':1,'page':2};info=self.service.export_info(q);rows=list(csv.DictReader(io.StringIO(''.join(self.service.export_csv(q)))));self.assertEqual(len(rows),6);self.assertEqual(info['records'],6);self.assertEqual(sum(float(r['sales']) for r in rows),155)
    def test_monthly_contract_does_not_invent_daily_values(self):
        meta=metadata_result({'granularity':'month'},4,'2013-01','2017-08',['2013-01','2017-08'],[{'store_nbr':1}],['DAIRY'])
        p=normalize({'start_date':'2013-01-15'},meta);self.assertEqual(p['effective_start'],'2013-01');self.assertEqual(meta['max_date'],'2017-08-31')
        for aggregation in ['day','week']:
            with self.assertRaises(ValueError):normalize({'aggregation':aggregation},meta)
    def test_large_daily_range_uses_weekly_chart(self):
        m=metadata_result({'granularity':'day'},1,'2013-01-01','2017-08-15',['2013-01','2017-08'],[],[]);p=normalize({'aggregation':'day'},m);self.assertEqual(p['aggregation'],'week');self.assertEqual(p['requested_aggregation'],'day')
    def test_api_and_streaming_headers(self):
        app=FastAPI();app.include_router(create_history_router(csv_repository=self.repo));client=TestClient(app)
        self.assertEqual(client.get('/favorita/metadata?source=csv').json()['total_records'],8)
        self.assertEqual(client.get('/favorita/summary?source=csv&year=2017').json()['summary']['sales'],155)
        self.assertEqual(client.get('/favorita/summary?source=csv&start_date=bad').status_code,422)
        self.assertEqual(client.get('/favorita/summary?source=missing').status_code,422)
        self.assertEqual(client.get('/favorita/metadata?source=mongo').status_code,503)
        export=client.get('/favorita/export.csv?source=csv&family=DAIRY&limit=1');self.assertEqual(export.headers['x-export-records'],'4');self.assertEqual(len(list(csv.DictReader(io.StringIO(export.text)))),4)
        for route in ['trends','category-performance','store-performance','promotion-analysis']:
            self.assertEqual(client.get('/favorita/'+route+'?source=csv').status_code,200)
    def test_mongo_indexed_bounds_and_literal_regex(self):
        mongo=MongoHistoryRepository(None);mongo.monthly=False;mongo.date_string=False;mongo.date_field='date';mongo.sales_field='sales';mongo.promo_field='onpromotion';p=self.service.params({'store_nbr':'1','family':'DAIRY','onpromotion':'yes'});stages=mongo.pipeline(p);self.assertEqual(stages[0]['$match']['store_nbr'],{'$in':[1]});self.assertIsInstance(stages[0]['$match']['date']['$gte'],dt.datetime);self.assertIn('$lt',stages[0]['$match']['date']);self.assertEqual(stages[-1]['$match']['onpromotion'],{'$gt':0})
        mongo.monthly=True;mongo.date_field='month';p=normalize({},metadata_result({'granularity':'month'},1,'2017-01','2017-02',['2017-01','2017-02'],[],[]));self.assertEqual(mongo.pipeline(p)[0]['$match']['month'],{'$gte':'2017-01','$lte':'2017-02'})
    def test_import_source_validates_before_database_writes(self):
        rows=list(source_rows(self.fixture.root/'train.csv'));self.assertEqual(len(rows),8);self.assertIsInstance(rows[0]['date'],dt.datetime)
        invalid=self.fixture.root/'invalid.csv';invalid.write_text('id,date,store_nbr,family,sales,onpromotion\n1,2017-02-30,1,DAIRY,2,0\n');db=MagicMock()
        with self.assertRaises(ValueError):import_daily(db,invalid)
        db.__getitem__.assert_not_called()

class Cursor(list):
    def sort(self,key,direction):return Cursor(sorted(self,key=lambda r:r[key],reverse=direction<0))

class MemoryCollection:
    def __init__(self,rows=()):self.rows={r['_id']:dict(r) for r in rows};self.batches=[];self.indexes=[]
    def find(self,query):return Cursor(dict(r) for r in self.rows.values())
    def find_one(self,query):return next((dict(r) for r in self.rows.values() if all(r.get(k)==v for k,v in query.items())),None)
    def count_documents(self,query):return len(self.rows)
    def create_index(self,keys,**kwargs):self.indexes.append((keys,kwargs))
    def update_one(self,query,update,upsert=False):
        self.rows.setdefault(query['_id'],dict(query)).update(update['$set'])
    def bulk_write(self,operations,ordered=False):
        self.batches.append(len(operations))
        for operation in operations:
            row=operation._doc['$setOnInsert'];self.rows.setdefault(row['_id'],dict(row))
    def aggregate(self,pipeline):
        rows=list(self.rows.values());return [{'_id':None,'count':len(rows),'first':min(r['date'] for r in rows),'last':max(r['date'] for r in rows),'sales':sum(r['sales'] for r in rows)}]

class MemoryDatabase(dict):
    def __missing__(self,key):self[key]=MemoryCollection();return self[key]

class TestDailyImport(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.TestFavoritaExplorer();self.fixture.setUp();self.db=MemoryDatabase()
        self.db['products']=MemoryCollection([{'_id':'product-1','quantity':7,'cost_price':100,'unit_price':125}]);self.db['sales']=MemoryCollection([{'_id':'receipt-1','total':250}]);self.db['historical_sales']=MemoryCollection([{'_id':'month-1','month':'2017-01','total_sales':150}]);self.db['dataset_stores']=MemoryCollection([{'_id':1,'store_nbr':1,'city':'Quito'}])
    def tearDown(self):self.fixture.tearDown()
    def test_import_is_batched_idempotent_and_preserves_operational_data(self):
        from import_favorita_daily import protected_snapshot
        before=protected_snapshot(self.db);first=import_daily(self.db,self.fixture.root/'train.csv',batch_size=2);second=import_daily(self.db,self.fixture.root/'train.csv',batch_size=2)
        self.assertEqual(first['records'],8);self.assertEqual(second['records'],8);self.assertEqual(len(self.db['favorita_daily_sales'].rows),8);self.assertEqual(max(self.db['favorita_daily_sales'].batches),2);self.assertEqual(protected_snapshot(self.db),before);self.assertEqual(self.db['favorita_import_metadata'].rows['favorita_daily_sales']['status'],'complete');self.assertEqual(len(self.db['favorita_daily_sales'].indexes),3);self.assertTrue(second['skipped_already_verified_import']);self.assertEqual(len(self.db['favorita_daily_sales'].batches),4)
    def test_unmanaged_or_changed_source_is_rejected(self):
        path=self.fixture.root/'train.csv';import_daily(self.db,path);before=dict(self.db['favorita_daily_sales'].rows);path.write_text(path.read_text().replace(',10,0',',11,0'))
        with self.assertRaises(ValueError):import_daily(self.db,path)
        self.assertEqual(before,self.db['favorita_daily_sales'].rows)
        other=MemoryDatabase();other['favorita_daily_sales']=MemoryCollection([{'_id':5,'sales':9}])
        with self.assertRaises(ValueError):import_daily(other,path)

if __name__=='__main__':unittest.main()
