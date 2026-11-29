"""Small deterministic demand baselines with chronological, non-overlapping splits.
These are practice forecasts, not a trained causal/promotion/holiday model.
"""
import datetime as dt
import math
import statistics

MODELS=('seasonal_naive_7','weekday_mean_8weeks')

def predict(training,dates,model):
    if model not in MODELS:raise ValueError('Unknown forecasting baseline')
    usable=[r for r in training if not r['stockout']]
    if not usable:raise ValueError('No uncensored daily observations are available')
    recent=training[-56:];means={}
    for weekday in range(7):
        values=[r['units_sold'] for r in recent if not r['stockout'] and dt.date.fromisoformat(r['date']).weekday()==weekday]
        means[weekday]=statistics.mean(values) if values else statistics.mean(r['units_sold'] for r in usable[-56:])
    last={}
    for r in usable:
        last[dt.date.fromisoformat(r['date']).weekday()]=r['units_sold']
    return [max(0,float(last.get(date.weekday(),means[date.weekday()]) if model=='seasonal_naive_7' else means[date.weekday()])) for date in dates]

def evaluate(training,holdout,model):
    dates=[dt.date.fromisoformat(r['date']) for r in holdout]
    values=predict(training,dates,model)
    scored=[(r,p) for r,p in zip(holdout,values) if not r['stockout']]
    errors=[abs(r['units_sold']-p) for r,p in scored];total=sum(r['units_sold'] for r,_ in scored)
    return {'mae':round(statistics.mean(errors),4) if errors else None,'wape_pct':round(sum(errors)/total*100,4) if total else None,'scored_days':len(errors),'excluded_stockout_days':len(holdout)-len(errors),'absolute_errors':errors,'predictions':values}

def report(rows,horizon=30):
    if len(rows)<112:raise ValueError('At least 112 daily observations are required')
    if horizon not in [7,14,30,60,90]:raise ValueError('Horizon must be 7, 14, 30, 60 or 90 days')
    if any(a['date']>=b['date'] for a,b in zip(rows,rows[1:])):raise ValueError('Training history must be ordered and unique')
    train,validation,test=rows[:-56],rows[-56:-28],rows[-28:]
    candidates={model:evaluate(train,validation,model) for model in MODELS}
    available=[model for model in MODELS if candidates[model]['mae'] is not None]
    if not available:raise ValueError('No uncensored validation observations are available')
    chosen=min(available,key=lambda model:candidates[model]['mae']);scored=evaluate(rows[:-28],test,chosen)
    first=dt.date.fromisoformat(rows[-1]['date'])+dt.timedelta(days=1);future_dates=[first+dt.timedelta(days=i) for i in range(horizon)];predicted=predict(rows,future_dates,chosen)
    errors=sorted(scored.pop('absolute_errors'));band=errors[min(len(errors)-1,math.ceil(.8*len(errors))-1)] if errors else None
    holdout=[{'date':r['date'],'actual':r['units_sold'],'predicted':round(p,3),'stockout':r['stockout']} for r,p in zip(test,scored.pop('predictions'))]
    for value in candidates.values():value.pop('absolute_errors');value.pop('predictions')
    return {'model':chosen,'horizon':horizon,'training_through':rows[-1]['date'],'validation_start':validation[0]['date'],'validation_end':validation[-1]['date'],'test_start':test[0]['date'],'test_end':test[-1]['date'],'candidates':candidates,'test':scored,'test_daily':holdout,'future':[{'date':date.isoformat(),'units':round(value,3),'lower':round(max(0,value-band),3) if band is not None else None,'upper':round(value+band,3) if band is not None else None} for date,value in zip(future_dates,predicted)],'band_note':'Illustrative ±80th percentile absolute test error, clipped at zero. This is not a calibrated probability interval. Stockout days are excluded from fitting and error scoring; zero-sales days with available stock remain observations. No future promotion, price or holiday assumptions are used.'}
