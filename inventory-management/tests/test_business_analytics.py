"""Hand-checkable financial edge cases; no database or network required."""
import datetime as dt
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from business_analytics import product_economics,inventory_report,validate_inventory,pos_date_range,INDIA,BusinessAnalytics


def product(**kw):
    return {'_id':'1','name':'Example','sku':'A','category':'Food','quantity':5,'cost_price':80,'unit_price':100,'low_stock_threshold':10,**kw}


class RetailCalculations(unittest.TestCase):
    def test_formulas_distinguish_margin_markup(self):
        r=product_economics(product())
        self.assertEqual((r['profit_per_unit'],r['gross_margin_pct'],r['markup_pct']),(20,20,25))
        self.assertEqual((r['inventory_cost_value'],r['potential_retail_value'],r['potential_profit']),(400,500,100))
        self.assertEqual((r['target_stock'],r['suggested_purchase_qty'],r['estimated_purchase_cost']),(20,15,1200))

    def test_missing_cost_never_inferred(self):
        r=product_economics(product(cost_price=None))
        for key in ['profit_per_unit','gross_margin_pct','markup_pct','potential_profit','inventory_cost_value','estimated_purchase_cost']:
            self.assertIsNone(r[key])
        self.assertEqual(r['potential_retail_value'],500)

    def test_zero_cost_and_zero_sell(self):
        free=product_economics(product(cost_price=0))
        self.assertEqual(free['gross_margin_pct'],100)
        self.assertIsNone(free['markup_pct'])
        zero=product_economics(product(unit_price=0))
        self.assertIsNone(zero['gross_margin_pct'])
        self.assertEqual(zero['profit_per_unit'],-80)
        self.assertEqual(zero['markup_pct'],-100)

    def test_negative_prices_invalid_and_negative_margin_valid(self):
        self.assertIsNone(product_economics(product(cost_price=-1))['cost_price'])
        self.assertIsNone(product_economics(product(unit_price='NaN'))['selling_price'])
        self.assertEqual(product_economics(product(cost_price=120))['gross_margin_pct'],-20)
        self.assertEqual(product_economics(product(cost_price=120))['potential_profit'],-100)

    def test_stock_status_zero_and_unknown(self):
        self.assertEqual(product_economics(product(quantity=0))['stock_status'],'out')
        self.assertEqual(product_economics(product(quantity=10))['stock_status'],'low')
        self.assertEqual(product_economics(product(quantity=11))['stock_status'],'healthy')
        self.assertEqual(product_economics(product(quantity=None))['stock_status'],'unknown')
        self.assertFalse(product_economics(product(low_stock_threshold=0))['high_stock'])
        self.assertTrue(product_economics(product(quantity=41))['high_stock'])
        self.assertEqual(product_economics(product(quantity=0,low_stock_threshold=0))['suggested_purchase_qty'],0)

    def test_missing_category_and_decimal_finance(self):
        r=product_economics(product(category=None,cost_price=.1,unit_price=.3,quantity=3))
        self.assertEqual(r['category'],'Uncategorised')
        self.assertEqual(r['potential_profit'],.6)
        self.assertEqual(r['gross_margin_pct'],66.67)

    def test_coverage_and_unweighted_average(self):
        rows=[product(),product(_id='2',quantity=10,cost_price=90),product(_id='3',cost_price=None),product(_id='4',quantity=0)]
        s=inventory_report(rows)['summary']
        self.assertEqual(s['inventory_cost_value'],1300)
        self.assertEqual(s['potential_retail_value'],2000)
        self.assertEqual(s['potential_gross_profit'],200)
        self.assertEqual(s['profit_priced_products'],3)
        self.assertEqual(s['margin_products'],3)
        self.assertEqual(s['average_gross_margin_pct'],16.67)
        self.assertEqual(s['low_stock'],4)
        self.assertEqual(s['out_of_stock'],1)

    def test_filters_rankings_pagination_and_null_order(self):
        rows=[product(_id=str(i),name=f'Product {i}',cost_price=80+i,supplier='A' if i%2 else 'B') for i in range(20)]
        d=inventory_report(rows,{'supplier':'A','page_size':'3','page':'2','sort':'gross_margin_pct','direction':'desc'})
        self.assertEqual(d['summary']['products'],10)
        self.assertEqual(len(d['table']['rows']),3)
        self.assertEqual(len(d['rankings']['gross_margin']),10)
        self.assertEqual(d['rankings']['gross_margin'][0]['cost_price'],81)
        self.assertEqual(inventory_report(rows,{'search':'NOT FOUND'})['summary']['products'],0)
        self.assertEqual(inventory_report([product(cost_price=120)],{'margin':'negative'})['summary']['products'],1)

    def test_validation(self):
        for params in [{'page':'0'},{'page_size':'999'},{'sort':'$where'},{'direction':'drop'},{'margin':'wrong'},{'stock':'wrong'},{'search':'x'*151}]:
            with self.subTest(params=params):
                with self.assertRaises(ValueError):validate_inventory(params)

    def test_pos_dates_use_indian_midnight_and_exclusive_end(self):
        now=dt.datetime(2026,11,19,14,tzinfo=INDIA)
        start,end=pos_date_range({'period':'yesterday'},now)
        self.assertEqual(start.isoformat(),'2026-11-17T18:30:00+00:00')
        self.assertEqual(end.isoformat(),'2026-11-18T18:30:00+00:00')
        start,end=pos_date_range({'period':'previous_month'},now)
        self.assertEqual(start.astimezone(INDIA).date(),dt.date(2026,10,1))
        self.assertEqual(end.astimezone(INDIA).date(),dt.date(2026,11,1))
        self.assertEqual(pos_date_range({'period':'all'},now),(None,None))
        with self.assertRaises(ValueError):pos_date_range({'period':'custom','start':'2026-02-30','end':'2026-03-01'},now)

    def test_inventory_is_independent_of_historical_availability(self):
        class Cursor(list):
            def limit(self,n):return self[:n]
        class Products:
            def find(self,*args):return Cursor([product()])
        class Database:
            def __getitem__(self,name):
                if name!='products':raise RuntimeError('Historical dataset offline')
                return Products()
        self.assertEqual(BusinessAnalytics(Database()).inventory({})['summary']['products'],1)


if __name__=='__main__':unittest.main()
