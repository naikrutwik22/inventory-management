"""Independent, read-only MongoDB analytics endpoints with safe errors."""
from fastapi import APIRouter, HTTPException, Request
from pymongo.errors import PyMongoError
from business_analytics import BusinessAnalytics, METRICS


def create_retail_router(db):
    router=APIRouter(prefix='/analytics',tags=['Retail business intelligence'])
    service=BusinessAnalytics(db)

    def checked(action):
        try:return action()
        except ValueError as exc:raise HTTPException(status_code=422,detail=str(exc))
        except PyMongoError:raise HTTPException(status_code=503,detail='This analytics source is temporarily unavailable. Other analytics sections remain independent. Check the database connection.')

    @router.get('/overview')
    def overview(request:Request):
        return checked(lambda:service.inventory(dict(request.query_params)))

    @router.get('/product-profitability')
    def profitability(request:Request):
        result=checked(lambda:service.inventory(dict(request.query_params)))
        return {'source':result['source'],'filters':result['filters'],**result['table']}

    @router.get('/top-products')
    def top_products(request:Request,metric:str='gross_margin'):
        if metric not in METRICS:raise HTTPException(status_code=422,detail='Invalid ranking metric')
        result=checked(lambda:service.inventory(dict(request.query_params)))
        return {'source':result['source'],'metric':metric,'rows':result['rankings'][metric]}

    @router.get('/inventory-summary')
    def inventory_summary(request:Request):
        result=checked(lambda:service.inventory(dict(request.query_params)))
        return {'source':result['source'],'summary':result['summary'],'stock_health':result['stock_health']}

    @router.get('/inventory-by-category')
    def categories(request:Request):
        result=checked(lambda:service.inventory(dict(request.query_params)))
        return {'source':result['source'],'rows':result['categories']}

    @router.get('/low-stock')
    def low_stock(request:Request):
        result=checked(lambda:service.inventory(dict(request.query_params)))
        return {'source':result['source'],**result['restocking']}

    @router.get('/pos')
    def pos(request:Request):
        return checked(lambda:service.pos(dict(request.query_params)))

    @router.get('/favorita/summary')
    def favorita(request:Request):
        return checked(lambda:service.favorita(dict(request.query_params)))

    return router
