"""Fitted time-series models and horizon-matched chronological evaluation.

Stdlib implementation: no random split, test-driven selection, or fake metrics.
Smoothing parameters are estimated on training one-step squared error over a
documented finite grid. Initial states use only the first training observations.
"""
import datetime as dt
import calendar
import math
import statistics

VERSION = 'real-demand-v1'
LABELS = {'naive':'Naive', 'ma_3':'Moving average · 3', 'ma_5':'Moving average · 5',
          'ma_7':'Moving average · 7', 'seasonal_naive':'Seasonal naive',
          'ses':'Fitted exponential smoothing', 'holt':'Fitted damped Holt trend'}
SEASONS = {'day':7, 'week':52, 'month':12}


class InsufficientData(ValueError):
    def __init__(self,message,details=None):
        super().__init__(message);self.details=details or {}


def metrics(actual,predicted):
    if len(actual)!=len(predicted):raise ValueError('Actual and predicted horizons must have equal lengths.')
    pairs=[(a,p) for a,p in zip(actual,predicted) if a is not None]
    if not pairs:return {'mae':None,'rmse':None,'observations':0}
    return {'mae':sum(abs(a-p) for a,p in pairs)/len(pairs),
            'rmse':math.sqrt(sum((a-p)**2 for a,p in pairs)/len(pairs)), 'observations':len(pairs)}


def quantile(values,q):
    a=sorted(values);at=(len(a)-1)*q;lo=int(at);hi=math.ceil(at)
    return a[lo]*(hi-at)+a[hi]*(at-lo) if hi!=lo else a[lo]


def outlier_bounds(values):
    known=[v for v in values if v is not None]
    if len(known)<4:return None
    q1,q3=quantile(known,.25),quantile(known,.75);iqr=q3-q1
    # A flat/intermittent series has no defensible IQR cap. Preserve it.
    if iqr<=0:return None
    return max(0,q1-3*iqr),q3+3*iqr


def training_values(values,season,treatment):
    """Causal seasonal/last-value fill is restricted to the supplied training fold."""
    bounds=outlier_bounds(values) if treatment=='cap_iqr' else None
    filled=[];imputed=capped=0
    for value in values:
        if value is None:
            if not filled:raise InsufficientData('Training starts with missing data.')
            value=filled[-season] if len(filled)>=season else filled[-1];imputed+=1
        elif bounds:
            clipped=min(bounds[1],max(bounds[0],value));capped+=clipped!=value;value=clipped
        filled.append(value)
    return filled,{'imputed_training_periods':imputed,'capped_training_periods':capped,
                   'cap_bounds':list(bounds) if bounds else None}


def smoothing(values,observed,model):
    """Fit alpha (and beta/phi) by a finite training-only SSE search."""
    alphas=(.05,.1,.2,.35,.5,.65,.8,.95,1.0)
    betas=(0,.05,.15,.3,.5,.8,1.0) if model=='holt' else (0,)
    phis=(.8,.9,.98,1.0) if model=='holt' else (1.0,)
    best=None
    for alpha in alphas:
        for beta in betas:
            for phi in phis:
                level=values[0];trend=0.;sse=0.;scored=0;start=1
                if model=='holt':level=values[1];trend=values[1]-values[0];start=2
                for i in range(start,len(values)):
                    y=values[i];pred=level+phi*trend
                    if observed[i] is not None:sse+=(y-pred)**2;scored+=1
                    new_level=alpha*y+(1-alpha)*pred
                    trend=beta*(new_level-level)+(1-beta)*phi*trend if model=='holt' else 0.
                    level=new_level
                candidate=(sse,alpha,beta,phi,level,trend,scored)
                if best is None or candidate[:4]<best[:4]:best=candidate
    _,alpha,beta,phi,level,trend,scored=best
    return {'alpha':alpha,'beta':beta if model=='holt' else None,'phi':phi if model=='holt' else None,
            'level':level,'trend':trend,'training_sse':best[0],'training_error_observations':scored,
            'fit_method':'Finite grid minimizing one-step training SSE; fixed initial states, not a global continuous optimum.'}


def fit_predict(observed,horizon,model,season,treatment='preserve'):
    values,quality=training_values(observed,season,treatment)
    if model=='naive':predicted=[values[-1]]*horizon;params={'last_value':values[-1]}
    elif model.startswith('ma_'):
        window=int(model.split('_')[1]);params={'window':window}
        if len(values)<window:raise InsufficientData('Moving-average window exceeds training history.')
        # A fixed-origin average forecast; no holdout observations update the window.
        predicted=[statistics.mean(values[-window:])]*horizon
    elif model=='seasonal_naive':
        if len(values)<2*season:raise InsufficientData('Seasonal naive requires two complete seasonal cycles in every training fold.')
        predicted=[values[-season+i%season] for i in range(horizon)];params={'seasonal_period':season}
    elif model in ['ses','holt']:
        if len(values)<3:raise InsufficientData('Smoothing needs at least three training periods.')
        params=smoothing(values,observed,model);phi=params['phi'] or 1.
        predicted=[params['level']+params['trend']*sum(phi**i for i in range(1,h+1)) for h in range(1,horizon+1)]
    else:raise ValueError('Unsupported forecast model')
    if any(not math.isfinite(p) for p in predicted):raise ValueError('The fitted model returned non-finite predictions.')
    return [max(0.,p) for p in predicted],{**params,**quality,'negative_predictions_clipped':sum(p<0 for p in predicted)}


def next_period(date,frequency):
    if frequency=='day':return date+dt.timedelta(days=1)
    if frequency=='week':return date+dt.timedelta(days=7)
    return dt.date(date.year+(date.month==12),date.month%12+1,1)


def period_end(date,frequency):
    value=dt.date.fromisoformat(date)
    return (value+dt.timedelta(days=6) if frequency=='week' else value.replace(day=calendar.monthrange(value.year,value.month)[1]) if frequency=='month' else value).isoformat()


def evaluate_series(series,frequency,horizon,folds=3,criterion='mae',treatment='preserve',missing_policy='causal'):
    dates=[r['date'] for r in series];values=[r['value'] for r in series];n=len(values);season=SEASONS[frequency]
    if any(next_period(dt.date.fromisoformat(a),frequency).isoformat()!=b for a,b in zip(dates,dates[1:])):
        raise ValueError('Model input must use a sorted, regular calendar with unknown periods retained as gaps.')
    minimum={'day':28,'week':16,'month':12}[frequency]
    if n>=2*season+2*horizon:minimum=max(minimum,2*season)
    details={'periods':n,'horizon':horizon,'minimum_training_periods':minimum,'required_periods':minimum+2*horizon}
    if n<minimum+2*horizon:
        raise InsufficientData('Insufficient historical data to generate a reliable forecast for this selection. A training segment, a horizon-sized validation block and a separate horizon-sized final test are required.',details)
    if missing_policy=='strict' and any(v is None for v in values):
        raise InsufficientData('The strict missing-data policy blocks forecasting because some periods are unknown or incomplete. Narrow the range or explicitly choose causal training imputation.',details)
    test_start=n-horizon;origins=[];unusable=[]
    for origin in range(test_start-horizon,minimum-1,-horizon):
        train=values[:origin];target=values[origin:origin+horizon]
        if sum(v is not None for v in train)>=minimum and sum(v is not None for v in train)/len(train)>=.8 and sum(v is not None for v in target)>=math.ceil(.8*horizon):origins.append(origin)
        else:unusable.append({'start':dates[origin],'end':dates[origin+horizon-1],'reason':'Insufficient observed coverage; skipped before computing any model errors.'})
        if len(origins)==folds:break
    if not origins:raise InsufficientData('Insufficient historical data: no pre-test validation block has at least 80% observed coverage.',details)
    origins.sort();count=len(origins)
    # Every candidate is scored at the same known targets, never at imputed labels.
    for origin in origins+[test_start]:
        train=values[:origin];target=values[origin:origin+horizon]
        if sum(v is not None for v in train)<minimum or sum(v is not None for v in train)/len(train)<.8 or sum(v is not None for v in target)<math.ceil(.8*horizon):
            raise InsufficientData('Insufficient historical data: at least 80% observed coverage is required in every training/validation/test segment. Missing targets are never zero-filled for evaluation.',details)
    candidates=[];skipped=[]
    for model in LABELS:
        validations=[];all_actual=[];all_pred=[]
        try:
            for origin in origins:
                predictions,params=fit_predict(values[:origin],horizon,model,season,treatment)
                actual=values[origin:origin+horizon];score=metrics(actual,predictions)
                validations.append({'training_start':dates[0],'training_end':dates[origin-1],'start':dates[origin],'end':dates[origin+horizon-1],
                                    'horizon':horizon,**score,'parameters':params})
                all_actual.extend(actual);all_pred.extend(predictions)
            candidates.append({'model':model,'label':LABELS[model],'validation':metrics(all_actual,all_pred),'validation_folds':validations})
        except (ValueError,ArithmeticError) as exc:skipped.append({'model':model,'reason':str(exc)})
    if not candidates:raise InsufficientData('No model could be fitted to the selected data.',details)
    # Simplicity order breaks exact ties. The final test is still unopened here.
    chosen=min(candidates,key=lambda r:(r['validation'][criterion],list(LABELS).index(r['model'])))['model']
    target=values[test_start:];holdout=[]
    for candidate in candidates:
        try:
            predicted,params=fit_predict(values[:test_start],horizon,candidate['model'],season,treatment)
            candidate['test']=metrics(target,predicted);candidate['test_parameters']=params
            for i,(actual,prediction) in enumerate(zip(target,predicted)):
                if len(holdout)<=i:holdout.append({'date':dates[test_start+i],'actual':actual,'predictions':{}})
                holdout[i]['predictions'][candidate['model']]=prediction
        except (ValueError,ArithmeticError) as exc:
            candidate['test']=None;candidate['test_error']=str(exc)
            if candidate['model']==chosen:raise InsufficientData('The validation-selected model failed at final evaluation; no replacement was selected using test results.')
    future,params=fit_predict(values,horizon,chosen,season,treatment)
    first=next_period(dt.date.fromisoformat(dates[-1]),frequency);predictions=[]
    for prediction in future:
        predictions.append({'date':first.isoformat(),'period_end':period_end(first.isoformat(),frequency),'prediction':prediction,'lower':None,'upper':None,'model':chosen});first=next_period(first,frequency)
    return {'version':VERSION,'selected_model':chosen,'selected_label':LABELS[chosen], 'selection_criterion':criterion,
            'selection_rule':'Lowest pooled rolling-origin validation '+criterion.upper()+'. Exact ties prefer the simpler model. Final test is never used for selection.',
            'models':candidates,'skipped_models':skipped,'holdout':holdout,'future':predictions,'fitted_parameters':params,
            'split':{'initial_training_start':dates[0],'initial_training_end':dates[origins[0]-1],
                     'initial_training_calendar_end':period_end(dates[origins[0]-1],frequency),
                     'final_test_training_start':dates[0],'final_test_training_end':dates[test_start-1],
                     'final_test_training_calendar_end':period_end(dates[test_start-1],frequency),
                     'test_start':dates[test_start],'test_end':dates[-1],'test_periods':horizon,
                     'test_calendar_end':period_end(dates[-1],frequency),
                     'test_observations':sum(v is not None for v in target),'validation_folds':count,
                     'validation_horizon':horizon,'test_horizon':horizon,'future_fit_through':dates[-1],'future_fit_calendar_end':period_end(dates[-1],frequency)},
            'skipped_validation_blocks':unusable,
            'uncertainty':'Forecast uncertainty has not been statistically quantified. MAE/RMSE describe held-out error, not a confidence percentage.',
            'notes':['Future predictions are refitted on all available historical periods after model selection and final evaluation.',
                     'All negative model predictions are clipped to zero; evaluation uses the same clipping policy.',
                     'Missing targets are never scored. Causal seasonal/last-observation estimates are used only within each training fold when requested.',
                     'Optional IQR capping is learned separately from each training fold; actual validation/test targets remain unchanged.',
                     'Chart dates identify period starts. Calendar end dates are reported separately; incomplete boundary weeks/months are excluded.',
                     'Only one validation origin is available; model-selection evidence is limited.' if count==1 else f'{count} expanding-window validation origins, each predicting the full requested horizon.',
                     'SARIMA is not included: its added complexity has not been justified or independently validated for this selection.']}
