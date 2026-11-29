"""End-to-end local demo API: persistence, accurate money and atomic stock changes."""
import csv,io,json,sys,tempfile,unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from presentation_store import PresentationStore
from presentation_routes import create_presentation_router

class PresentationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'presentation.sqlite';self.store=PresentationStore(self.path);app=FastAPI();app.include_router(create_presentation_router(self.store));self.client=TestClient(app)
    def tearDown(self):self.temp.cleanup()
    def test_ready_catalogue_and_sample_provenance(self):
        status=self.client.get('/health').json();self.assertEqual(status['products'],220);self.assertEqual(status['receipts'],1500);self.assertFalse(status['mongodb_used']);self.assertTrue(all(p['is_demo'] for p in self.client.get('/products').json()));self.assertTrue(self.client.get('/presentation/receipts').json()['is_demo'])
    def test_product_creation_duplicate_validation_edit_and_persistence(self):
        p={'name':'Presentation test rice','sku':'TEST-RICE','category':'Staples & Grains','quantity':10,'unit_price':100,'cost_price':80,'low_stock_threshold':3};r=self.client.post('/products',json=p);self.assertEqual(r.status_code,201);pid=r.json()['_id'];self.assertEqual(self.client.post('/products',json=p).status_code,422)
        self.assertEqual(self.client.put('/products/'+pid,json={'quantity':8}).json()['quantity'],8);self.assertEqual(PresentationStore(self.path).product(pid)['quantity'],8);self.assertEqual(self.client.put('/products/'+pid,json={'quantity':-1}).status_code,422);self.assertEqual(self.client.delete('/products/'+pid).status_code,200);self.assertEqual(self.client.get('/products/'+pid).status_code,404)
    def test_checkout_uses_authoritative_prices_and_records_cost_snapshot(self):
        p=self.store.products()[0];before=p['quantity'];r=self.client.post('/sales',json={'customer_name':'Demo evaluation','payment_mode':'UPI','discount':2,'items':[{'productId':p['_id'],'qty':2,'price':.01}]});self.assertEqual(r.status_code,201);receipt=r.json();self.assertEqual(receipt['subtotal'],round(p['unit_price']*2,2));self.assertEqual(receipt['total'],round(p['unit_price']*2-2,2));self.assertEqual(receipt['items'][0]['cost_price'],p['cost_price']);self.assertEqual(self.store.product(p['_id'])['quantity'],before-2);self.assertEqual(len(self.store.receipts()),1501);self.assertEqual(self.client.get('/sales/'+receipt['invoice_id']).json()['_id'],receipt['_id']);self.assertTrue(receipt['invoice_id'].startswith('DEMO-'))
    def test_failed_later_line_rolls_back_all_stock_and_receipts(self):
        a,b=self.store.products()[:2];before_a=a['quantity'];r=self.client.post('/sales',json={'items':[{'productId':a['_id'],'qty':1},{'productId':b['_id'],'qty':b['quantity']+1}]});self.assertEqual(r.status_code,422);self.assertEqual(self.store.product(a['_id'])['quantity'],before_a);self.assertEqual(len(self.store.receipts()),1500)
    def test_duplicate_lines_are_merged_before_stock_validation(self):
        p=self.store.products()[0];self.store.save_product({'quantity':1},p['_id']);r=self.client.post('/sales',json={'items':[{'productId':p['_id'],'qty':1},{'productId':p['_id'],'qty':1}]});self.assertEqual(r.status_code,422);self.assertEqual(self.store.product(p['_id'])['quantity'],1)
    def test_concurrent_checkout_cannot_oversell_last_unit(self):
        p=self.store.products()[0];self.store.save_product({'quantity':1},p['_id'])
        def buy(_):
            try:self.store.sale({'items':[{'productId':p['_id'],'qty':1}]});return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(buy,range(2)))
        self.assertEqual(results.count(True),1);self.assertEqual(self.store.product(p['_id'])['quantity'],0);self.assertEqual(len(self.store.receipts()),1501)
    def test_validation_prevents_invalid_totals_and_empty_sales(self):
        p=self.store.products()[0]
        for body in [{'items':[]},{'items':[{'productId':p['_id'],'qty':0}]},{'items':[{'productId':p['_id'],'qty':1}],'discount':1000000},{'items':[{'productId':p['_id'],'qty':1}],'payment_mode':'Unknown'}]:self.assertEqual(self.client.post('/sales',json=body).status_code,422)
        self.assertEqual(len(self.store.receipts()),1500);self.assertEqual(self.store.product(p['_id'])['quantity'],p['quantity'])
    def test_inventory_report_filters_pagination_and_exact_paired_values(self):
        d=self.client.get('/analytics/overview').json();s=d['summary'];self.assertEqual(s['catalog_products'],220);self.assertEqual(s['products'],220);self.assertAlmostEqual(s['paired_potential_retail_value']-s['paired_inventory_cost_value'],s['potential_gross_profit'],places=2);self.assertTrue(d['source']['is_demo']);self.assertEqual(len(self.client.get('/analytics/product-profitability?page_size=100').json()['rows']),100);self.assertEqual(self.client.get('/analytics/overview?search=FCT-01-01').json()['summary']['products'],4);self.assertEqual(self.client.get('/analytics/overview?page_size=999').status_code,422)
    def test_forecast_download_count_dates_and_safe_validation(self):
        response=self.client.get('/forecast/export.csv?sku=FCT-01-01-01&horizon=7');rows=list(csv.DictReader(io.StringIO(response.text)));self.assertEqual(response.status_code,200);self.assertEqual(len(rows),7);self.assertEqual(response.headers['x-export-records'],'7');self.assertEqual(rows[0]['date'],'2026-11-22');self.assertEqual(rows[-1]['date'],'2026-11-28');self.assertTrue(all(r['is_demo']=='True' for r in rows));self.assertEqual(self.client.get('/forecast/export.csv?sku=../main.py').status_code,422);self.assertEqual(self.client.get('/forecast/export.csv?sku=FCT-01-01-01&horizon=99').status_code,422)
    def test_today_dashboard_reconciles_new_receipt_and_inventory(self):
        p=self.store.products()[0];before=self.client.get('/dashboard/summary').json();receipt=self.client.post('/sales',json={'items':[{'productId':p['_id'],'qty':1}]}).json();after=self.client.get('/dashboard/summary').json();self.assertEqual(after['sales_count_today'],before['sales_count_today']+1);self.assertAlmostEqual(after['sales_today']-before['sales_today'],receipt['total'],places=2);self.assertAlmostEqual(before['inventory_valuation']-after['inventory_valuation'],p['unit_price'],places=2)
if __name__=='__main__':unittest.main()
