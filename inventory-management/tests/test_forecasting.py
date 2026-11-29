"""Forecasting data integrity and time-ordered baseline correctness."""
import copy,csv,datetime as dt,json,sys,unittest
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from seed_forecasting_data import catalogue,daily_series,validate_rows,TARGET
from forecast_baselines import report,predict,evaluate

class ForecastingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.products=catalogue();cls.dates=[dt.date(2025,1,1)+dt.timedelta(days=i) for i in range(180)];cls.rows=daily_series(cls.products[0],cls.dates)
    def test_catalogue_growth_and_separation(self):
        self.assertEqual(len(self.products),220);self.assertEqual(sum(p['is_new'] for p in self.products),120);self.assertEqual(len({p['sku'] for p in self.products}),220);self.assertTrue(all(p['is_demo'] for p in self.products));self.assertEqual(len({p['category'] for p in self.products}),6)
    def test_generation_deterministic_and_input_unchanged(self):
        product=copy.deepcopy(self.products[0]);self.assertEqual(daily_series(product,self.dates),self.rows);self.assertEqual(product,self.products[0])
    def test_history_contiguous_and_sold_units_never_exceed_supply(self):
        validate_rows(self.rows);self.assertEqual(len(self.rows),180);self.assertTrue(all(0<=r['units_sold']<=r['available_units'] for r in self.rows));self.assertTrue(any(r['stockout'] for r in self.rows));self.assertTrue(any(r['onpromotion'] for r in self.rows))
        broken=copy.deepcopy(self.rows);broken[1]['date']=broken[0]['date']
        with self.assertRaises(ValueError):validate_rows(broken)
    def test_predictable_weekday_series_has_zero_test_error(self):
        rows=[{'date':d.isoformat(),'units_sold':d.weekday()+1,'stockout':0} for d in self.dates];d=report(rows);self.assertEqual(d['test']['mae'],0);self.assertEqual(d['test']['wape_pct'],0);self.assertEqual(d['test']['scored_days'],28)
        for r in d['future']:self.assertEqual(r['units'],dt.date.fromisoformat(r['date']).weekday()+1)
    def test_stockout_days_excluded_but_real_zeroes_kept(self):
        rows=[{'date':d.isoformat(),'units_sold':0,'stockout':0} for d in self.dates];rows[-1]['stockout']=1;rows[-1]['units_sold']=999;d=report(rows);self.assertEqual(d['test']['scored_days'],27);self.assertEqual(d['test']['excluded_stockout_days'],1);self.assertEqual(d['test']['mae'],0);self.assertIsNone(d['test']['wape_pct']);self.assertTrue(all(r['units']==0 for r in d['future']))
    def test_validation_and_test_splits_are_chronological(self):
        d=report(self.rows);self.assertLess(d['validation_end'],d['test_start']);self.assertEqual(d['training_through'],self.rows[-1]['date']);self.assertGreater(d['future'][0]['date'],d['training_through']);self.assertEqual(len(d['future']),30)
    def test_holdout_actuals_do_not_leak_into_predictions_or_model_selection(self):
        before=report(self.rows);changed=copy.deepcopy(self.rows)
        for row in changed[-28:]:row['units_sold']+=100
        after=report(changed);self.assertEqual(before['model'],after['model']);self.assertEqual(before['candidates'],after['candidates']);self.assertEqual([r['predicted'] for r in before['test_daily']],[r['predicted'] for r in after['test_daily']]);self.assertNotEqual(before['test']['mae'],after['test']['mae'])
    def test_nonnegative_outputs_and_horizon_validation(self):
        for horizon in [7,14,30,60,90]:
            d=report(self.rows,horizon);self.assertEqual(len(d['future']),horizon);self.assertTrue(all(0<=r['lower']<=r['units']<=r['upper'] for r in d['future']))
        with self.assertRaises(ValueError):report(self.rows[:100])
        with self.assertRaises(ValueError):report(self.rows,0)
    def test_entire_saved_dataset_matches_manifest_and_product_files(self):
        manifest=json.loads((TARGET/'manifest.json').read_text());data=json.loads((TARGET/'catalogue.json').read_text());counts=Counter();keys=set();totals=Counter()
        with (TARGET/'daily-sales.csv').open(newline='') as source:
            for row in csv.DictReader(source):
                key=(row['sku'],row['date']);self.assertNotIn(key,keys);keys.add(key);counts[row['sku']]+=1;self.assertEqual(row['is_demo'],'True');units=int(row['units_sold']);self.assertLessEqual(units,int(row['available_units']));totals['rows']+=1;totals['units']+=units;totals['stockouts']+=int(row['stockout']);totals['promotions']+=int(row['onpromotion']);totals['zeros']+=units==0
        self.assertEqual(len(counts),220);self.assertEqual(set(counts.values()),{730});self.assertEqual(totals['rows'],160600);self.assertEqual(totals['rows'],manifest['daily_records']);self.assertEqual(totals['units'],manifest['units_sold']);self.assertEqual(totals['stockouts'],manifest['stockout_days']);self.assertEqual(totals['promotions'],manifest['promotion_days']);self.assertEqual(totals['zeros'],manifest['zero_sales_days']);self.assertFalse(manifest['database_written'])
        for product in data['catalogue']:
            payload=json.loads((TARGET/'history'/(product['sku']+'.json')).read_text());validate_rows(payload['daily']);self.assertEqual(len(payload['daily']),730);self.assertTrue(payload['is_demo']);self.assertAlmostEqual(product['forecast_30d'],sum(r['units'] for r in payload['forecast']['future']),places=1);self.assertEqual(product['test_mae'],payload['forecast']['test']['mae']);self.assertGreater(payload['forecast']['future'][0]['date'],manifest['last_date'])

if __name__=='__main__':unittest.main()
