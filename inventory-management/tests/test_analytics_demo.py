"""Synthetic data arithmetic, source isolation and repeatability."""
import copy
import datetime as dt
from decimal import Decimal
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from seed_analytics_demo import build_demo_receipts,INDIA,COLLECTION

PRODUCTS=[{'_id':'one','sku':'A','name':'Rice','category':'Staples','unit_price':100,'cost_price':80,'quantity':10}, {'_id':'two','sku':'B','name':'Milk','category':'Dairy','unit_price':50,'cost_price':42,'quantity':0}, {'_id':'three','sku':'C','name':'Unknown cost','unit_price':10}, {'_id':'four','sku':'D','name':'Zero price','unit_price':0,'cost_price':0}]


class DemoGenerator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=build_demo_receipts(PRODUCTS,1500,dt.date(2026,11,20))

    def test_at_least_1000_unique_explicitly_synthetic_receipts(self):
        self.assertEqual(len(self.rows),1500)
        self.assertEqual(len({r['_id'] for r in self.rows}),1500)
        self.assertTrue(all(r['is_demo'] and r['data_source']=='synthetic_analytics_demo' for r in self.rows))
        self.assertTrue(all(r['invoice_id'].startswith('DEMO-') for r in self.rows))

    def test_every_invoice_reconciles_exactly_in_cents(self):
        for r in self.rows:
            subtotal=sum(Decimal(str(i['price']))*i['qty'] for i in r['items'])
            cost=sum(Decimal(str(i['cost_price']))*i['qty'] for i in r['items'])
            self.assertEqual(subtotal,Decimal(str(r['subtotal'])))
            self.assertEqual(subtotal-Decimal(str(r['discount'])),Decimal(str(r['total'])))
            self.assertEqual(subtotal-Decimal(str(r['discount']))-cost,Decimal(str(r['simulated_net_gross_profit'])))
            self.assertTrue(all(i['qty']>0 for i in r['items']))

    def test_calendar_and_payment_variation(self):
        dates={r['created_at'].astimezone(INDIA).date() for r in self.rows}
        self.assertEqual(len(dates),540)
        self.assertEqual(max(dates),dt.date(2026,11,20))
        self.assertEqual({r['payment_mode'] for r in self.rows},{'UPI','Cash','Card','Credit'})
        self.assertTrue(any(r['discount']>0 for r in self.rows))
        self.assertTrue(any(r['discount']==0 for r in self.rows))

    def test_missing_costs_are_not_fabricated(self):
        self.assertEqual({i['product_id'] for r in self.rows for i in r['items']},{'one','two'})
        self.assertTrue(all(i['cost_source']=='catalogue_snapshot_for_synthetic_simulation' for r in self.rows for i in r['items']))

    def test_generation_does_not_modify_stock_or_prices(self):
        before=copy.deepcopy(PRODUCTS)
        build_demo_receipts(PRODUCTS,5,dt.date(2026,11,20))
        self.assertEqual(PRODUCTS,before)

    def test_deterministic_ids_and_values_for_repeat_runs(self):
        a=build_demo_receipts(PRODUCTS,10,dt.date(2026,11,20))
        b=build_demo_receipts(PRODUCTS,10,dt.date(2026,11,20))
        self.assertEqual(a,b)
        self.assertNotEqual(COLLECTION,'sales')

    def test_invalid_generation_requests(self):
        for count in [0,100001]:
            with self.assertRaises(ValueError):build_demo_receipts(PRODUCTS,count)
        with self.assertRaises(ValueError):build_demo_receipts([],1000)


if __name__=='__main__':unittest.main()
