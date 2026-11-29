"""Read-only Part B endpoints. CSV mode is explicit and never presented as MongoDB."""
from fastapi import APIRouter,HTTPException,Request
from fastapi.responses import StreamingResponse
from pymongo.errors import PyMongoError
from favorita_history import HistoricalExplorer,CsvHistoryRepository,HistoricalSourceUnavailable
from favorita_mongo import MongoHistoryRepository


def create_history_router(db=None,csv_repository=None,mongo_repository=None):
    router=APIRouter(prefix='/favorita',tags=['Favorita Historical Data Explorer'])
    services={'csv':HistoricalExplorer(csv_repository or CsvHistoryRepository()),'mongo':HistoricalExplorer(mongo_repository or MongoHistoryRepository(db))}
    def run(request,action):
        params=dict(request.query_params);source=params.get('source','mongo')
        if source not in services:raise HTTPException(422,'Source must be mongo or csv')
        try:return action(services[source],params)
        except ValueError as exc:raise HTTPException(422,str(exc))
        except (HistoricalSourceUnavailable,FileNotFoundError):raise HTTPException(503,'This historical source is unavailable. Check MongoDB configuration, or explicitly select Original source CSV if the local files are present.')
        except PyMongoError:raise HTTPException(503,'MongoDB historical data is unavailable. No local or synthetic source has been silently substituted.')
    @router.get('/metadata')
    def metadata(request:Request):return run(request,lambda service,p:service.metadata())
    @router.get('/summary')
    def summary(request:Request):return run(request,lambda service,p:service.summary(p))
    @router.get('/records')
    def records(request:Request):return run(request,lambda service,p:service.records(p))
    @router.get('/export-info')
    def export_info(request:Request):return run(request,lambda service,p:service.export_info(p))
    @router.get('/export.csv')
    def export(request:Request):
        def action(service,p):
            info=service.export_info(p)
            return StreamingResponse(service.export_csv(p),media_type='text/csv',headers={'Content-Disposition':'attachment; filename="favorita-filtered.csv"','X-Export-Records':str(info['records']),'Access-Control-Expose-Headers':'X-Export-Records'})
        return run(request,action)
    @router.get('/trends')
    def trends(request:Request):return run(request,lambda service,p:{'source':service.metadata()['source'],'rows':service.summary(p)['trends']})
    @router.get('/category-performance')
    def categories(request:Request):return run(request,lambda service,p:{'source':service.metadata()['source'],'rows':service.summary(p)['families']})
    @router.get('/store-performance')
    def stores(request:Request):return run(request,lambda service,p:{'source':service.metadata()['source'],'rows':service.summary(p)['stores']})
    @router.get('/promotion-analysis')
    def promotions(request:Request):return run(request,lambda service,p:{'source':service.metadata()['source'],'rows':service.summary(p)['promotions']})
    @router.get('/compare-months')
    def compare_months(request:Request):return run(request,lambda service,p:service.compare('months',p))
    @router.get('/compare-years')
    def compare_years(request:Request):return run(request,lambda service,p:service.compare('years',p))
    @router.get('/compare-stores')
    def compare_stores(request:Request):return run(request,lambda service,p:service.compare('stores',p))
    return router
