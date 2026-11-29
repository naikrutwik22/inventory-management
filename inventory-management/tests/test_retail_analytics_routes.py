"""HTTP validation and source-isolation checks without a live database."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pymongo.errors import PyMongoError
from retail_analytics_routes import create_retail_router


class Cursor(list):
    def limit(self,n):return self[:n]


class Products:
    def find(self,*args):
        return Cursor([{'_id':'one','name':'Item','sku':'SKU','quantity':5,'cost_price':80,'unit_price':100,'low_stock_threshold':10}])


class History:
    def aggregate(self,*args,**kwargs):raise PyMongoError('sensitive-driver-configuration-must-not-leak')


class Sales:
    def aggregate(self,*args,**kwargs):return [{'summary':[],'trends':[],'payments':[],'items':[]}]
    def count_documents(self,*args):return 0


class Database:
    def __getitem__(self,name):return {'products':Products(),'historical_sales':History(),'sales':Sales()}[name]


class RetailRoutes(unittest.TestCase):
    def setUp(self):
        self.app=FastAPI();self.app.include_router(create_retail_router(Database()));self.client=TestClient(self.app)

    def test_historical_failure_does_not_disable_operational_analytics(self):
        response=self.client.get('/analytics/favorita/summary')
        self.assertEqual(response.status_code,503)
        self.assertNotIn('sensitive-driver',response.text)
        inventory=self.client.get('/analytics/overview')
        self.assertEqual(inventory.status_code,200)
        self.assertEqual(inventory.json()['summary']['potential_gross_profit'],100)

    def test_invalid_inputs_return_422(self):
        for path in ['/analytics/top-products?metric=invalid','/analytics/overview?page_size=1000','/analytics/overview?sort=bad','/analytics/favorita/summary?group=day','/analytics/pos?period=invalid']:
            with self.subTest(path=path):self.assertEqual(self.client.get(path).status_code,422)

    def test_no_pos_history_does_not_invent_receipts(self):
        result=self.client.get('/analytics/pos').json()
        self.assertFalse(result['has_history'])
        self.assertEqual(result['summary']['orders'],0)
        self.assertEqual(result['products'],[])
        self.assertEqual(result['trends'],[])

    def test_demo_receipts_use_their_own_collection(self):
        class DemoSales(Sales):
            def aggregate(self,*args,**kwargs):
                return [{'summary':[{'orders':2,'revenue':150,'discounts':0,'undated_orders':0}], 'trends':[], 'payments':[], 'items':[], 'weekdays':[]}]
            def count_documents(self,*args):return 2
        class SeparateDatabase(Database):
            def __getitem__(self,name):
                if name=='analytics_demo_sales':return DemoSales()
                return super().__getitem__(name)
        app=FastAPI();app.include_router(create_retail_router(SeparateDatabase()));client=TestClient(app)
        demo=client.get('/analytics/pos?dataset=demo').json()
        actual=client.get('/analytics/pos?dataset=actual').json()
        self.assertEqual(demo['summary']['orders'],2)
        self.assertTrue(demo['source']['is_demo'])
        self.assertEqual(demo['source']['collection'],'analytics_demo_sales')
        self.assertIn('SYNTHETIC DEMO DATA',demo['note'])
        self.assertEqual(actual['summary']['orders'],0)
        self.assertFalse(actual['source']['is_demo'])
        self.assertEqual(actual['source']['collection'],'sales')
        self.assertEqual(client.get('/analytics/pos?dataset=arbitrary_collection').status_code,422)

    def test_pagination_and_sources(self):
        result=self.client.get('/analytics/product-profitability?page=999&page_size=1').json()
        self.assertEqual(result['page'],1)
        self.assertEqual(result['source']['collection'],'products')
        self.assertEqual(result['rows'][0]['category'],'Uncategorised')


if __name__=='__main__':unittest.main()
