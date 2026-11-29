"""Independent original-CSV reconciliation and real HTTP forecast verification.

Run with the presentation FastAPI server on port 8002. No source collections or
operational products/receipts are written. Only derived forecast runs are saved.
"""
import calendar
import csv
import datetime as dt
import json
import math
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8002'


def get(path):
    with urllib.request.urlopen(BASE+path,timeout=60) as response:return json.load(response)


def post(path,payload):
    request=urllib.request.Request(BASE+path,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=60) as response:return json.load(response)


def main():
    before=get('/presentation/status');raw={};records=0
    with (ROOT/'backend/data/store-sales-time-series-forecasting/train.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            records+=1
            if row['store_nbr']=='1' and row['family']=='GROCERY I':
                assert row['date'] not in raw,'Source has ambiguous duplicate identity'
                raw[row['date']]=float(row['sales'])
    months={};month_counts={}
    for date,value in raw.items():
        m=date[:7];months[m]=months.get(m,0)+value;month_counts[m]=month_counts.get(m,0)+1
    checks=0;results=[]
    for frequency,horizon in [('day',7),('day',14),('day',30),('month',1),('month',3),('month',6),('month',12),('week',4)]:
        r=post('/forecast/run',{'source':'favorita_csv','store_nbr':1,'family':'GROCERY I','granularity':frequency,'horizon':horizon})
        assert not r['source']['is_synthetic'];assert r['quality']['duplicate_records']==0;assert len(r['future'])==horizon;checks+=3
        for point in r['series']:
            if frequency=='day':expected=raw.get(point['date'])
            elif frequency=='month':
                month=point['date'][:7];year,m=map(int,month.split('-'));expected=months[month] if month_counts[month]==calendar.monthrange(year,m)[1] else None
            else:
                start=dt.date.fromisoformat(point['date']);days=[(start+dt.timedelta(days=i)).isoformat() for i in range(7)]
                expected=sum(raw[d] for d in days) if all(d in raw for d in days) else None
            assert point['value']==expected,(frequency,point,expected);checks+=1
        for model in r['models']:
            scored=[(p['actual'],p['predictions'][model['model']]) for p in r['holdout'] if p['actual'] is not None]
            mae=sum(abs(a-p) for a,p in scored)/len(scored);rmse=math.sqrt(sum((a-p)**2 for a,p in scored)/len(scored))
            assert abs(mae-model['test']['mae'])<1e-8;assert abs(rmse-model['test']['rmse'])<1e-8
            assert model['test']['observations']==len(scored);assert model['evaluation_horizon']==horizon;checks+=4
        if frequency=='day':
            train_end=r['split']['final_test_training_end'];last=raw[train_end]
            assert all(p['predictions']['naive']==last for p in r['holdout']);checks+=1
            start=dt.date.fromisoformat(train_end);recent=[raw[(start-dt.timedelta(days=i)).isoformat()] for i in range(7)]
            assert all(abs(p['predictions']['ma_7']-sum(recent)/7)<1e-8 for p in r['holdout']);checks+=1
        assert all(p['lower'] is None and p['upper'] is None and p['prediction']>=0 for p in r['future']);checks+=1
        assert not r['restocking']['available'];checks+=1
        with urllib.request.urlopen(BASE+'/forecast/runs/'+r['id']+'/export.csv',timeout=30) as response:
            exported=list(csv.DictReader(response.read().decode().splitlines()))
        assert len(exported)==horizon;checks+=1
        saved=get('/forecast/runs/'+r['id']);assert saved['fingerprint']==r['fingerprint'];checks+=1
        results.append({'frequency':frequency,'horizon':horizon,'selected':r['selected_label'],'selected_test':r['selected_test'],'models':len(r['models']),
                        'periods':len(r['series']),'unknown':r['quality']['unknown_periods'],'validation_origins':r['split']['validation_folds'],
                        'test_range':[r['split']['test_start'],r['split']['test_calendar_end']],'future_range':[r['future'][0]['date'],r['future'][-1]['period_end']],
                        'total_prediction':r['forecast_total'],'id':r['id']})
    copilot=post('/copilot/query',{'query':'Favorita forecast GROCERY I store 1 next 7 days','historical_source':'csv'})
    assert copilot['plan']['source']=='forecast';assert copilot['plan']['forecast_data']=='favorita_csv';assert not copilot['is_demo'];assert len(copilot['table']['rows'])==7;checks+=4
    after=get('/presentation/status');assert before['products']==after['products'];assert before['receipts']==after['receipts'];checks+=2
    report={'status':'passed','independent_assertions':checks,'original_csv_records_scanned':records,'selected_store_family_records':len(raw),
            'source':'Actual Favorita train.csv, store 1 / GROCERY I; no simulated training records','cases':results,
            'copilot_real_forecast':copilot['answer'],'operational_sample_counts_unchanged':{'products':after['products'],'receipts':after['receipts']},
            'live_mongodb':'Unavailable in this environment; SRV operation not permitted. No live POS forecast or MongoDB persistence success is claimed.'}
    (ROOT/'tests/part_d_results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
