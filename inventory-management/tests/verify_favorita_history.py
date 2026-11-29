"""Independently stream original CSV, then verify read-only explorer calculations."""
import csv,io,json,math,sys,time
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from favorita_history import HistoricalExplorer,CsvHistoryRepository
from favorita_explorer import DATA_DIR
from favorita_history_routes import create_history_router
from fastapi import FastAPI
from fastapi.testclient import TestClient

def main():
    started=time.monotonic();service=HistoricalExplorer(CsvHistoryRepository());meta=service.metadata()
    cases=[('all',{}),('first_day',{'start_date':'2013-01-01','end_date':'2013-01-01'}),('middle_day',{'start_date':'2015-06-17','end_date':'2015-06-17'}),('last_day',{'start_date':'2017-08-15','end_date':'2017-08-15'}),('multiple_years',{'start_date':'2014-04-12','end_date':'2016-09-05'}),('combined',{'start_date':'2017-08-01','end_date':'2017-08-15','store_nbr':'1','family':'DAIRY','onpromotion':'yes'}),('promotion_yes',{'onpromotion':'yes'}),('promotion_no',{'onpromotion':'no'})]+[(year,{'year':year}) for year in meta['years']]
    expected={name:{'records':0,'sales':0.0} for name,_ in cases};stores=defaultdict(float);families=defaultdict(float);months=defaultdict(float);years=defaultdict(float)
    for r in csv.DictReader((DATA_DIR/'train.csv').open(newline='')):
        sales=float(r['sales']);promo=int(r['onpromotion']);stores[int(r['store_nbr'])]+=sales;families[r['family']]+=sales;months[r['date'][:7]]+=sales;years[r['date'][:4]]+=sales
        for name,p in cases:
            if p.get('start_date','0000')<=r['date']<=p.get('end_date','9999') and (not p.get('year') or r['date'][:4]==p['year']) and (not p.get('store_nbr') or r['store_nbr']==p['store_nbr']) and (not p.get('family') or r['family']==p['family']) and (p.get('onpromotion','all')=='all' or (promo>0 if p['onpromotion']=='yes' else promo==0)):
                expected[name]['records']+=1;expected[name]['sales']+=sales
    checks=[]
    def check(label,truth):
        if not truth:raise AssertionError(label)
        checks.append(label)
    close=lambda a,b:math.isclose(a,b,rel_tol=1e-9,abs_tol=.01)
    for name,p in cases:
        d=service.summary(p);e=expected[name];check(name+' count',d['summary']['records']==e['records']);check(name+' sales',close(d['summary']['sales'],e['sales']));check(name+' trend sum',close(sum(r['sales'] for r in d['trends']),e['sales']));check(name+' category sum',close(sum(r['sales'] for r in d['families']),e['sales']));check(name+' store sum',close(sum(r['sales'] for r in d['stores']),e['sales']))
    full=service.summary({});check('highest store',full['stores'][0]['label']==max(stores,key=stores.get));check('lowest store',full['stores'][-1]['label']==min(stores,key=stores.get));check('highest family',full['families'][0]['label']==max(families,key=families.get));check('lowest family',full['families'][-1]['label']==min(families,key=families.get))
    for kind,p,a,b in [('months',{'month_a':'2013-01','month_b':'2017-08'},months['2013-01'],months['2017-08']),('years',{'year_a':'2013','year_b':'2017'},years['2013'],years['2017']),('stores',{'store_a':'1','store_b':'54'},stores[1],stores[54])]:
        d=service.compare(kind,p);check(kind+' A',close(d['a']['summary']['sales'],a));check(kind+' B',close(d['b']['summary']['sales'],b));check(kind+' difference',close(d['difference'],b-a))
    selection={'start_date':'2017-08-15','end_date':'2017-08-15'}
    rows=list(csv.DictReader(io.StringIO(''.join(service.export_csv({**selection,'limit':25,'page':2})))));check('CSV row count independent of page',len(rows)==expected['last_day']['records']);check('CSV sales total',close(sum(float(r['sales']) for r in rows),expected['last_day']['sales']))
    a=service.records({**selection,'limit':25,'page':1});b=service.records({**selection,'limit':25,'page':2});last=service.records({**selection,'limit':25,'page':999999});check('non-overlapping pages',not {r['source_id'] for r in a['rows']}&{r['source_id'] for r in b['rows']});check('last page clamped',last['page']==last['pages']);check('real page total',a['total']==len(rows))
    app=FastAPI();app.include_router(create_history_router(csv_repository=service.repo));client=TestClient(app)
    response=client.get('/favorita/summary',params={'source':'csv',**selection});check('real CSV ASGI route',response.status_code==200 and response.json()['summary']['records']==len(rows))
    for size in [25,50,100]:check('server page size '+str(size),len(client.get('/favorita/records',params={'source':'csv','limit':size}).json()['rows'])==size)
    for invalid in [{'start_date':'2012-01-01'},{'year':'2018'},{'start_date':'2017-08-15','end_date':'2013-01-01'}]:check('invalid range '+str(invalid),client.get('/favorita/summary',params={'source':'csv',**invalid}).status_code==422)
    result={'status':'passed','verification':'Original CSV streamed independently; API exercised in-process through ASGI, not live network or MongoDB','checks':len(checks),'assertions':checks,'source':{'records':meta['total_records'],'first_date':meta['first_date'],'last_date':meta['last_date'],'stores':meta['store_count'],'families':meta['family_count']},'expected_summaries':expected,'elapsed_seconds':round(time.monotonic()-started,2)}
    path=Path(__file__).with_name('favorita_history_results.json');path.write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['assertions','expected_summaries']},indent=2))
if __name__=='__main__':main()
