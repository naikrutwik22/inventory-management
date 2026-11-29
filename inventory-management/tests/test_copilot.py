"""Grounded answers, provenance, planner boundaries and failure handling."""
import datetime as dt
import json
import math
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pymongo.errors import ConfigurationError
from copilot import Copilot,Plan,Question,ProviderUnavailable,ai_plan,local_plan,create_copilot_router,ROOT
from favorita_history import CsvHistoryRepository
import test_favorita_explorer as fixtures


class Store:
    def products(self):
        return [dict(_id='a',sku='A',name='Rice',category='Food',supplier='Farm',quantity=5,cost_price=80,unit_price=100,low_stock_threshold=10),
                dict(_id='b',sku='B',name='Milk',category='Dairy',quantity=0,cost_price=None,unit_price=50,low_stock_threshold=3),
                dict(_id='c',sku='C',name='Soap',category='Care',quantity=100,cost_price=120,unit_price=100,low_stock_threshold=10)]
    def receipts(self):
        return [{'created_at':date,'total':total,'discount':100*qty-total,'payment_mode':payment,'items':[{'productId':'a','name':'Rice','qty':qty,'price':100}]} for date,total,payment,qty in
                [('2026-11-21T19:00:00+00:00',90,'Cash',1),('2026-11-22T18:29:59+00:00',200,'UPI',2),('2026-11-22T18:30:00+00:00',300,'UPI',3)]]


class CopilotTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'OPENAI_API_KEY':'','OPENROUTER_API_KEY':'','COPILOT_PROVIDER':'','COPILOT_MODEL':'','OPENAI_MODEL':'gpt-4.1-mini'});self.env.start()
        self.fixture=fixtures.TestFavoritaExplorer(methodName='test_exact_totals_and_no_join_multiplication');self.fixture.setUp()
        self.c=Copilot(store=Store(),csv_repository=CsvHistoryRepository(self.fixture.engine))
        app=FastAPI();app.include_router(create_copilot_router(service=self.c));self.client=TestClient(app)
    def tearDown(self):self.fixture.tearDown();self.env.stop()
    def ask(self,q,**kw):return self.c.ask(Question(query=q,**kw))
    def values(self,r):return {m['label']:m['value'] for m in r['metrics']}
    def test_count_reads_actual_records_not_prompt_count(self):
        r=self.ask('How many products do we have?');self.assertEqual(self.values(r)['Matching products'],3);self.assertTrue(r['sources'][0]['is_demo']);self.assertEqual(r['engine'],'local_data_query')
    def test_low_stock_count_is_not_limited_to_displayed_rows(self):
        r=self.ask('Top 1 low stock products');self.assertEqual(self.values(r)['Matching products'],2);self.assertEqual(len(r['table']['rows']),1)
    def test_out_of_stock_does_not_include_positive_low_stock(self):
        r=self.ask('Which products are out of stock?');self.assertEqual([x['sku'] for x in r['table']['rows']],['B'])
    def test_restock_uses_shared_targets_and_never_invents_cost(self):
        r=self.ask('Which products need restocking?');items={x['sku']:x for x in r['table']['rows']};self.assertEqual(items['A']['suggested_purchase_qty'],15);self.assertEqual(items['A']['estimated_purchase_cost'],1200);self.assertIsNone(items['B']['estimated_purchase_cost'])
    def test_valuation_distinguishes_potential_profit_and_missing_cost(self):
        r=self.ask('What is our inventory value?');v=self.values(r);self.assertEqual(v['Inventory cost'],12400);self.assertEqual(v['Potential retail value'],10500);self.assertEqual(v['Potential gross profit'],-1900);self.assertEqual(v['Profit coverage'],2)
    def test_gross_margin_ranking_and_negative_margin(self):
        r=self.ask('Top 1 products by gross margin');self.assertEqual(r['table']['rows'][0]['gross_margin_pct'],20)
        r=self.ask('Which products have negative margins?');self.assertEqual(r['table']['rows'][0]['sku'],'C')
    def test_excess_stock_uses_disclosed_rule(self):
        r=self.ask('Which products have excessive stock?');self.assertEqual([x['sku'] for x in r['table']['rows']],['C']);self.assertIn('4 ×',r['notes'][-1])
    def test_literal_product_lookup_and_unknown_product(self):
        self.assertEqual(self.ask('What is the stock of Rice?')['table']['rows'][0]['stock'],5)
        r=self.ask('What is the stock of nonexistent?');self.assertEqual(r['table']['rows'],[]);self.assertIn('No products',r['answer'])
    def test_context_followup_and_source_change_drop_stale_filters(self):
        a=self.ask('Top 1 products by gross margin for "Rice"');b=self.ask('And top 2?',previous=a['plan']);self.assertEqual(b['plan']['product'],'Rice');self.assertEqual(b['plan']['top'],2)
        c=self.ask('And Favorita families in 2017?',previous=b['plan'],historical_source='csv');self.assertEqual(c['plan']['product'],'');self.assertEqual(c['plan']['source'],'favorita')
    def test_pos_india_date_boundaries_use_receipts_not_stock(self):
        r=self.ask('Sales from 2026-11-22 to 2026-11-22');v=self.values(r);self.assertEqual(v['Invoice revenue'],290);self.assertEqual(v['Transactions'],2);self.assertEqual(v['Average order value'],145);self.assertEqual(v['Units sold'],3)
    def test_older_pos_year_does_not_select_favorita(self):
        r=self.ask('What were our sales in 2016?');self.assertEqual(r['plan']['source'],'pos');self.assertEqual(self.values(r)['Invoice revenue'],0)
    def test_payments_sorted_by_transaction_count_and_product_units(self):
        r=self.ask('What payment method was most used?');self.assertEqual(r['table']['rows'][0]['label'],'UPI');self.assertEqual(r['table']['rows'][0]['orders'],2)
        r=self.ask('Which products sold the most?');self.assertEqual(r['table']['rows'][0]['quantity'],6);self.assertEqual(r['table']['rows'][0]['gross_revenue'],600)
    def test_no_pos_history_does_not_use_product_stock(self):
        with patch.object(self.c.store,'receipts',return_value=[]):r=self.ask('What were our sales?')
        self.assertIn('history is unavailable',r['answer']);self.assertEqual(r['metrics'],[])
    def test_no_matching_dates_has_undefined_aov(self):
        r=self.ask('Sales in March 2020');self.assertEqual(self.values(r)['Transactions'],0);self.assertIsNone(self.values(r)['Average order value'])
    def test_sales_profit_requires_actual_cost_snapshots(self):
        r=self.ask('What was our sales profit?');self.assertIsNone(self.values(r)['Receipt gross profit after discounts']);self.assertIn('snapshots',r['answer'])
        receipts=[{**r,'items':[{**i,'cost_price':80} for i in r['items']]} for r in self.c.store.receipts()]
        with patch.object(self.c.store,'receipts',return_value=receipts):r=self.ask('What was our sales profit?')
        self.assertEqual(self.values(r)['Receipt gross profit after discounts'],110)
    def test_product_revenue_never_implies_invoice_discount_allocation(self):
        r=self.ask('What was sales revenue for "Rice"?');self.assertEqual(self.values(r)['Product revenue before discounts'],600);self.assertEqual(self.values(r)['Matching units sold'],6);self.assertIn('before invoice discounts',r['answer'])
    def test_pos_trends_respect_week_and_year_grouping(self):
        r=self.ask('Show yearly sales trends');self.assertEqual(r['table']['rows'][0]['label'],'2026');self.assertEqual(r['table']['rows'][0]['orders'],3)
        r=self.ask('Show weekly sales trends');self.assertTrue(r['table']['rows'][0]['label'].startswith('2026-W'));self.assertEqual(sum(x['revenue'] for x in r['table']['rows']),590)
    def test_historical_figures_from_fixture_and_never_inr(self):
        r=self.ask('Favorita top 1 families in January 2017',historical_source='csv');self.assertEqual(self.values(r)['Historical sales volume'],150);self.assertEqual(r['table']['rows'][0]['sales'],100);self.assertFalse(r['is_demo']);self.assertNotIn('₹',r['answer']);self.assertIn('2017-01-01 to 2017-01-31',r['answer'])
    def test_historical_combined_store_family_promotion_filters(self):
        r=self.ask('Favorita "GROCERY I" store 1 with promotion in 2017',historical_source='csv');self.assertEqual(self.values(r)['Historical sales volume'],100)
    def test_historical_comparison_uses_shared_service(self):
        r=self.ask('Compare Favorita 2016 vs 2017',historical_source='csv');self.assertEqual(self.values(r)['Volume difference'],125);self.assertAlmostEqual(self.values(r)['Change'],125/30*100)
    def test_month_without_year_asks_for_year(self):
        r=self.ask('Favorita sales in January',historical_source='csv');self.assertIn('specify a year',r['answer']);self.assertEqual(r['metrics'],[])
    def test_current_dates_cannot_be_substituted_with_all_historical_data(self):
        r=self.ask('Favorita sales today',historical_source='csv');self.assertIn('cannot answer current relative-date',r['answer']);self.assertEqual(r['metrics'],[])
        r=self.ask('What was inventory value in 2016?');self.assertIn('current stock snapshot',r['answer']);self.assertEqual(r['metrics'],[])
    def test_historical_source_never_silently_falls_back(self):
        r=self.client.post('/copilot/query',json={'query':'Favorita sales in 2017','historical_source':'mongo'});self.assertEqual(r.status_code,503);self.assertIn('No sample data',r.json()['detail'])
    def test_forecast_horizon_and_calculated_error_metrics(self):
        r=self.ask('Sample forecast for FCT-01-01-01 for next 7 days');data=json.loads((ROOT/'frontend/data/forecast-demo/history/FCT-01-01-01.json').read_text())['forecast'];v=self.values(r)
        self.assertEqual(len(r['table']['rows']),7);self.assertAlmostEqual(v['Forecast demand'],round(sum(x['units'] for x in data['future'][:7]),2))
        errors=[(x['predicted']-x['actual'])**2 for x in data['test_daily'] if not x['stockout']];self.assertAlmostEqual(v['Test RMSE'],round(math.sqrt(sum(errors)/len(errors)),4));self.assertTrue(r['is_demo'])
    def test_forecast_ambiguity_never_picks_pack_size(self):
        r=self.ask('Sample forecast Brown Rice for the next 7 days');self.assertIn('Specify one SKU',r['answer']);self.assertEqual(len(r['table']['rows']),4)
    def test_real_operational_forecast_cannot_use_synthetic_by_default(self):
        c=Copilot();r=c.ask(Question(query='What is our forecast demand?'));self.assertIn('No verified forecast trained on operational POS',r['answer']);self.assertEqual(r['metrics'],[])
    def test_category_projection_is_computed_not_fixed_percentage(self):
        r=self.ask('Which sample forecast categories are expected to increase?');self.assertEqual(len(r['table']['rows']),6)
        for row in r['table']['rows']:self.assertAlmostEqual(row['growth_pct'],(row['forecast_units']/row['baseline_units']-1)*100,places=1)
    def test_unsupported_questions_and_write_requests_do_not_query_data(self):
        with patch.object(self.c,'products',side_effect=AssertionError('must not query')):
            self.assertIn('Ask about',self.ask('Who won the world cup?')['answer']);self.assertIn('read-only',self.ask('delete all products')['answer'])
    def test_invalid_request_and_query_plan_fields_rejected(self):
        for payload in [{'query':' '},{'query':'x'*2001},{'query':'Top 999 low stock products'},{'query':'Forecast FCT-01-01-01 next 60 days'},{'query':'hi','source':'$where'},{'query':'hi','previous':{'source':'inventory','$where':'secret'}},{'query':'hi','database':'admin'}]:
            with self.subTest(payload=str(payload)[:60]):self.assertEqual(self.client.post('/copilot/query',json=payload).status_code,422)
    def test_database_failure_is_sanitized(self):
        db=MagicMock();db.__getitem__.return_value.find.side_effect=ConfigurationError('sensitive-secret-uri');app=FastAPI();app.include_router(create_copilot_router(db=db));c=TestClient(app)
        r=c.post('/copilot/query',json={'query':'How many products?'});self.assertEqual(r.status_code,503);self.assertNotIn('sensitive',r.text)
    def test_missing_key_status_truthful_and_no_outbound_call(self):
        with patch('copilot.urllib.request.urlopen') as request:
            s=self.c.status();self.ask('How many products?');request.assert_not_called()
        self.assertFalse(s['provider_configured']);self.assertEqual(s['engine'],'local_data_query')
    def test_actual_ai_tool_planning_uses_strict_schema_and_no_data_rows(self):
        plan=Plan(source='inventory',intent='count');reply={'choices':[{'message':{'tool_calls':[{'function':{'name':'retail_query','arguments':plan.model_dump_json()}}]}}]}
        response=MagicMock();response.__enter__.return_value.read.return_value=json.dumps(reply).encode()
        # The legacy strict planner is retained as a reusable validated adapter;
        # live requests now use the multi-tool conversational agent instead.
        with patch.dict(os.environ,{'OPENAI_API_KEY':'test-key'}),patch('copilot.urllib.request.urlopen',return_value=response) as request:
            planned=ai_plan(Question(query='How many products?'));payload=json.loads(request.call_args.args[0].data)
        self.assertEqual(planned,plan)
        schema=payload['tools'][0]['function']['parameters'];self.assertFalse(schema['additionalProperties']);self.assertEqual(set(schema['required']),set(schema['properties']));self.assertFalse(payload['store']);self.assertNotIn('Milk',json.dumps(payload))
    def test_invalid_ai_tool_output_falls_back_visibly(self):
        with patch.dict(os.environ,{'OPENAI_API_KEY':'test-key'}),patch('copilot_llm.request_message',side_effect=ProviderUnavailable('AI provider returned an invalid response.')):r=self.ask('How many products?')
        self.assertEqual(r['engine'],'local_data_query');self.assertIn('AI provider',r['notes'][0]);self.assertEqual(self.values(r)['Matching products'],3)


if __name__=='__main__':unittest.main()
