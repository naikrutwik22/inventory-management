"""Offline analytic correctness tests with hand-checkable daily records."""
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from favorita_explorer import FavoritaExplorer


class TestFavoritaExplorer(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        fixtures = {
            'stores': [['store_nbr','city','state','type','cluster'], [1,'Quito','Pichincha','A',1], [2,'Cuenca','Azuay','B',2]],
            'train': [['id','date','store_nbr','family','sales','onpromotion'],
                      [1,'2016-01-01',1,'GROCERY I',10,0],
                      [2,'2016-01-02',1,'GROCERY I',20,1],
                      [3,'2017-01-01',1,'GROCERY I',40,2],
                      [4,'2017-01-01',1,'DAIRY',0,0],
                      [5,'2017-01-01',2,'DAIRY',20,0],
                      [6,'2017-01-02',1,'GROCERY I',60,3],
                      [7,'2017-01-02',2,'DAIRY',30,0],
                      [8,'2017-02-01',1,'DAIRY',5,1]],
            'oil': [['date','dcoilwtico'], ['2017-01-01',50], ['2017-01-02',''], ['2017-02-01',100]],
            'transactions': [['date','store_nbr','transactions'], ['2017-01-01',1,100], ['2017-01-01',2,200], ['2017-01-02',1,110], ['2017-01-02',2,210]],
            'holidays_events': [['date','type','locale','locale_name','description','transferred'],
                                ['2017-01-01','Holiday','National','Ecuador','New year','False'],
                                ['2017-01-01','Event','Local','Quito','Extra event','False'],
                                ['2017-01-02','Holiday','Local','Cuenca','City holiday','False'],
                                ['2017-02-01','Holiday','National','Ecuador','Transferred','True']]
        }
        for name, rows in fixtures.items():
            with (self.root / (name+'.csv')).open('w', newline='') as f:
                csv.writer(f).writerows(rows)
        self.engine = FavoritaExplorer(self.root, self.root/'cache')

    def tearDown(self):
        self.temp.cleanup()

    def query(self, **p):
        return self.engine.dashboard({'start':'2017-01-01','end':'2017-02-01', **p})

    def test_exact_totals_and_no_join_multiplication(self):
        d = self.query()
        self.assertEqual(d['summary']['records'],6)
        self.assertEqual(d['summary']['sales'],155)
        self.assertEqual(d['summary']['onpromotion'],6)
        self.assertEqual(d['summary']['zero_records'],1)
        self.assertEqual(d['context']['transactions'],620)
        self.assertEqual(d['context']['observed_store_days'],4)
        self.assertEqual(d['context']['store_days'],5)
        self.assertEqual(d['context']['average_oil_price'],75)
        self.assertEqual(d['context']['oil_days'],2)
        self.assertEqual(sum(t['value'] for t in d['trend']),155)
        self.assertEqual(sum(t['value'] for t in d['families']),155)

    def test_combined_dimensions_and_ranges(self):
        d = self.query(stores='1', families='GROCERY I', cities='Quito', states='Pichincha', types='A', clusters='1', months='1', weekdays='0|1', promotion='yes', min_sales='30', max_sales='60', min_promo='2', max_promo='3')
        self.assertEqual(d['summary']['sales'],100)
        self.assertEqual(d['summary']['records'],2)
        self.assertEqual(self.query(min_oil='60')['summary']['sales'],5)
        self.assertEqual(self.query(min_transactions='150')['summary']['sales'],50)
        self.assertEqual(self.query(zero='only')['summary']['records'],1)

    def test_holiday_scope_deduplication_and_transferred_originals(self):
        self.assertEqual(self.query(holiday='yes')['summary']['records'],4)
        self.assertEqual(self.query(holiday='yes')['summary']['sales'],90)
        self.assertEqual(self.query(holiday='no')['summary']['sales'],65)
        self.assertEqual(self.query(holiday='yes', stores='1')['summary']['sales'],40)

    def test_search_is_literal_and_safe(self):
        self.assertEqual(self.query(search='quItO')['summary']['sales'],105)
        self.assertEqual(self.query(search='2')['summary']['sales'],50)
        self.assertEqual(self.query(search='%')['summary']['records'],0)
        self.assertEqual(self.query(search="' OR 1=1 --")['summary']['records'],0)

    def test_comparison_and_averages(self):
        d = self.query(end='2017-01-02', stores='1', families='GROCERY I', compare='year', metric='average')
        self.assertEqual(d['comparison']['sales'],30)
        self.assertAlmostEqual(d['comparison']['change_pct'],233.3333333)
        self.assertTrue(d['comparison']['complete'])
        self.assertEqual(d['trend'][0]['value'],50)
        self.assertEqual(d['families'][0]['value'],50)
        self.assertFalse(self.query(compare='previous')['comparison']['complete'])

    def test_pagination_sort_and_full_export(self):
        first = self.query(page_size='2', sort='sales', table_direction='asc')
        second = self.query(page_size='2', page='2', sort='sales', table_direction='asc')
        self.assertEqual([r['sales'] for r in first['table']['rows']],[0,5])
        self.assertEqual([r['sales'] for r in second['table']['rows']],[20,30])
        self.assertEqual(first['summary'],second['summary'])
        self.assertEqual(first['ranking'],second['ranking'])
        self.assertEqual(self.query(page='1000', page_size='2')['table']['page'],3)
        exported = list(csv.DictReader(io.StringIO(''.join(self.engine.export_csv({'start':'2017-01-01','end':'2017-02-01','page_size':'2'})))))
        self.assertEqual(len(exported),6)
        self.assertEqual(sum(float(r['sales']) for r in exported),155)

    def test_groupings_and_empty_data(self):
        for group in ['day','week','month','quarter','year']:
            with self.subTest(group=group):
                self.assertEqual(sum(r['value'] for r in self.query(group=group)['trend']),155)
        d=self.query(families='NOT A FAMILY')
        self.assertEqual(d['summary']['sales'],0)
        self.assertEqual(d['table']['total'],0)
        self.assertEqual(d['trend'],[])
        self.assertIsNone(d['top_family'])

    def test_bad_filters_fail_before_query(self):
        for p in [{'start':'bad'},{'start':'2018-01-01','end':'2017-01-01'},{'group':'DROP TABLE sales'}, {'sort':'id;DELETE'}, {'table_direction':'oops'}, {'min_sales':'nan'}, {'max_oil':'inf'}, {'min_promo':'-1'}, {'page':'0'}, {'page_size':'101'}, {'top':'55'}, {'min_sales':'20','max_sales':'10'}]:
            with self.subTest(p=p):
                with self.assertRaises(ValueError):
                    self.engine.dashboard(p)

    def test_cache_reuse_and_metadata(self):
        self.assertEqual(self.engine.metadata()['records'],8)
        self.query()
        other=FavoritaExplorer(self.root,self.root/'cache')
        self.assertEqual(other.metadata()['records'],8)
        self.assertEqual(other.dashboard({'metric':'records'})['summary']['records'],8)


if __name__=='__main__':
    unittest.main()
