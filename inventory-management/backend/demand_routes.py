"""Typed forecasting, history and reproducible CSV export API."""
import csv
import io
import re
import sqlite3
from typing import Literal
from fastapi import APIRouter,HTTPException
from fastapi.responses import Response
from pymongo.errors import PyMongoError
from favorita_history import HistoricalSourceUnavailable
from demand_models import InsufficientData
from demand_forecasting import DemandForecasting,ForecastRequest


def create_demand_router(db=None,service=None):
    router=APIRouter(prefix='/forecast',tags=['Real demand forecasting']);service=service or DemandForecasting(db)
    def call(action):
        try:return action()
        except InsufficientData as exc:raise HTTPException(422,{'code':'insufficient_history','message':str(exc),'details':exc.details}) from None
        except (PyMongoError,HistoricalSourceUnavailable,RuntimeError):raise HTTPException(503,'The selected MongoDB source is unavailable. No synthetic dataset or other source has been substituted.') from None
        except (FileNotFoundError,OSError):raise HTTPException(503,'The selected genuine source files or forecast run storage are unavailable.') from None
        except sqlite3.Error:raise HTTPException(503,'The local source index or saved-run database is unavailable; check the data files.') from None
        except ValueError as exc:raise HTTPException(422,str(exc)) from None
    @router.get('/metadata')
    def metadata(source:Literal['favorita_csv','favorita_mongo','pos']='favorita_csv'):
        return call(lambda:service.sources.metadata(source))
    @router.post('/run')
    def run(body:ForecastRequest):return call(lambda:service.run(body))
    @router.get('/runs')
    def recent(storage:Literal['local','mongo']='local'):return call(lambda:service.store.recent(storage))
    def fetch(run_id,storage):
        if not re.fullmatch(r'[a-f0-9]{32}',run_id):raise HTTPException(422,'Invalid forecast run identifier')
        result=call(lambda:service.store.get(run_id,storage))
        if result is None:raise HTTPException(404,'Saved forecast run not found in the selected storage')
        return result
    @router.get('/runs/{run_id}')
    def detail(run_id:str,storage:Literal['local','mongo']='local'):return fetch(run_id,storage)
    @router.get('/runs/{run_id}/export.csv')
    def export(run_id:str,storage:Literal['local','mongo']='local',kind:Literal['future','test','models']='future'):
        report=fetch(run_id,storage);out=io.StringIO();writer=csv.writer(out)
        common=[report['source']['id'],report['entity']['label'],report['granularity'],report['horizon']]
        prefix=['source','entity','granularity','horizon']
        def safe(value):
            s=str(value);return "'"+s if s.startswith(('=','+','-','@','\t','\r')) else value
        common=[safe(v) for v in common]
        if kind=='future':
            writer.writerow(prefix+['period_start','period_end','prediction','model','lower','upper'])
            for r in report['future']:writer.writerow(common+[r['date'],r.get('period_end',r['date']),r['prediction'],r['model'],r['lower'],r['upper']])
        elif kind=='test':
            writer.writerow(prefix+['date','actual','selected_prediction','naive_prediction'])
            for r in report['holdout']:writer.writerow(common+[r['date'],r['actual'],r['predictions'][report['selected_model']],r['predictions']['naive']])
        else:
            writer.writerow(prefix+['model','validation_mae','validation_rmse','test_mae','test_rmse','test_observations','selected'])
            for r in report['models']:
                t=r.get('test') or {};writer.writerow(common+[r['model'],r['validation']['mae'],r['validation']['rmse'],t.get('mae'),t.get('rmse'),t.get('observations'),r['model']==report['selected_model']])
        return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="demand-{run_id}-{kind}.csv"'})
    return router
