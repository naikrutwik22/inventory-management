"""Same-origin presentation API: sample operations, real formulas, no MongoDB."""
import csv,datetime as dt,io,json,re
from fastapi import APIRouter,HTTPException,Request
from fastapi.responses import Response
from pydantic import BaseModel,Field,FiniteFloat,ConfigDict
from typing import Optional
from business_analytics import inventory_report,validate_inventory,receipt_report
from presentation_store import PresentationStore,ROOT

class Product(BaseModel):
    name:str=Field(min_length=1,max_length=150)
    sku:str=Field(min_length=1,max_length=100)
    category:str=Field(min_length=1,max_length=100)
    quantity:int=Field(ge=0)
    unit_price:FiniteFloat=Field(ge=0)
    cost_price:FiniteFloat=Field(default=0,ge=0)
    low_stock_threshold:int=Field(default=10,ge=0)
    supplier:str=''
    pack_size:str=''
    barcode:str=''
    unit:str='pack'
    emoji:str='📦'

class ProductPatch(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:Optional[str]=Field(default=None,min_length=1,max_length=150)
    sku:Optional[str]=Field(default=None,min_length=1,max_length=100)
    category:Optional[str]=Field(default=None,min_length=1,max_length=100)
    quantity:Optional[int]=Field(default=None,ge=0)
    unit_price:Optional[FiniteFloat]=Field(default=None,ge=0)
    cost_price:Optional[FiniteFloat]=Field(default=None,ge=0)
    low_stock_threshold:Optional[int]=Field(default=None,ge=0)
    supplier:Optional[str]=None
    pack_size:Optional[str]=None
    barcode:Optional[str]=None
    unit:Optional[str]=None
    emoji:Optional[str]=None

class SaleItem(BaseModel):
    productId:Optional[str]=None
    product_id:Optional[str]=None
    name:str=''
    qty:int=Field(ge=1)
    price:Optional[FiniteFloat]=Field(default=None,ge=0)
    unit:str='pack'
class Sale(BaseModel):
    items:list[SaleItem]=Field(min_length=1,max_length=200)
    customer_name:str=Field(default='Sample customer',max_length=150)
    customer:str=Field(default='',max_length=150)
    payment_mode:str='Cash'
    discount:FiniteFloat=Field(default=0,ge=0)


def create_presentation_router(store=None):
    store=store or PresentationStore();router=APIRouter(tags=['Local presentation sandbox'])
    def checked(action):
        try:return action()
        except KeyError as exc:raise HTTPException(404,str(exc.args[0])) from None
        except ValueError as exc:raise HTTPException(422,str(exc)) from None
    @router.get('/presentation/status')
    def status():return store.status()
    @router.get('/health')
    def health():return {'status':'ok',**store.status()}
    @router.get('/products/low-stock')
    def low_stock():return [p for p in store.products() if p['quantity']<=p['low_stock_threshold']]
    @router.get('/products')
    def products(search:str='',category:str=''):
        return [p for p in store.products() if (not search or search.casefold() in (p['name']+' '+p['sku']).casefold()) and (not category or p['category']==category)]
    @router.post('/products',status_code=201)
    def create_product(body:Product):return checked(lambda:store.save_product(body.model_dump()))
    @router.get('/products/{pid}')
    def product(pid:str):return checked(lambda:store.product(pid))
    @router.put('/products/{pid}')
    def update_product(pid:str,body:ProductPatch):
        return checked(lambda:store.save_product(body.model_dump(exclude_unset=True,exclude_none=True),pid))
    @router.delete('/products/{pid}')
    def delete_product(pid:str):return checked(lambda:store.delete_product(pid))
    @router.get('/sales')
    def receipts():return store.receipts()
    @router.post('/sales',status_code=201)
    def sale(body:Sale):
        if body.payment_mode not in ['Cash','UPI','Card','Credit']:raise HTTPException(422,'Unsupported sample payment mode')
        if any(not (i.productId or i.product_id) for i in body.items):raise HTTPException(422,'Each line needs a product identifier')
        return checked(lambda:store.sale(body.model_dump()))
    @router.get('/sales/{sid}')
    def receipt(sid:str):
        result=next((r for r in store.receipts() if sid in [r['_id'],r['invoice_id']]),None)
        if result is None:raise HTTPException(404,'Sample receipt not found')
        return result
    @router.get('/presentation/receipts')
    def demo_receipts():
        return {'is_demo':True,'presentation':True,'source':'Local presentation sandbox','products':[{'id':p['_id'],'sku':p['sku'],'name':p['name'],'category':p['category']} for p in store.products()],'receipts':store.receipts()}
    @router.get('/analytics/overview')
    def overview(request:Request):
        def action():
            products=store.products();result=inventory_report(products,validate_inventory(dict(request.query_params)));
            for option in result['options']['products']:
                product=next(p for p in products if p['_id']==option['id']);option['name']=product['name']+' · '+product.get('pack_size','')+' · '+product['sku']
            result['source']={'collection':'presentation products','kind':'sample_inventory','is_demo':True,'currency':'INR'};return result
        return checked(action)
    @router.get('/analytics/product-profitability')
    def profitability(request:Request):
        result=overview(request);return {'source':result['source'],'filters':result['filters'],**result['table']}
    @router.get('/activities')
    def activities():return store.activities()
    @router.get('/dashboard/summary')
    def dashboard():
        d=inventory_report(store.products());s=d['summary'];today=dt.datetime.now(dt.timezone.utc).astimezone(dt.timezone(dt.timedelta(hours=5,minutes=30))).date().isoformat();receipts=[r for r in store.receipts() if (dt.datetime.fromisoformat(r['created_at']).astimezone(dt.timezone(dt.timedelta(hours=5,minutes=30))).date().isoformat()==today)]
        return {'is_demo':True,'total_products':s['products'],'inventory_valuation':s['potential_retail_value'],'potential_margin_pct':round(s['potential_gross_profit']/s['potential_retail_value']*100,2) if s['potential_retail_value'] else 0,'sales_today':round(sum(r['total'] for r in receipts),2),'sales_count_today':len(receipts),'low_stock_count':s['low_stock'],'out_of_stock_count':s['out_of_stock']}
    from copilot import create_copilot_router
    router.include_router(create_copilot_router(store=store))
    @router.get('/analytics/pos')
    def pos_report(request:Request):
        return checked(lambda:receipt_report(store.receipts(),store.products(),dict(request.query_params)))
    @router.get('/forecast/export.csv')
    def forecast_export(sku:str,horizon:int=30):
        if horizon not in [7,14,30]:raise HTTPException(422,'Horizon must be 7, 14 or 30')
        if not re.fullmatch(r'[A-Z0-9-]{1,70}',sku):raise HTTPException(422,'Invalid sample SKU')
        path=ROOT/'frontend'/'data'/'forecast-demo'/'history'/(sku+'.json')
        if not path.is_file():raise HTTPException(404,'Sample forecast not found')
        payload=json.loads(path.read_text());out=io.StringIO();writer=csv.writer(out);writer.writerow(['date','sku','expected_packs','illustrative_lower','illustrative_upper','is_demo'])
        for r in payload['forecast']['future'][:horizon]:writer.writerow([r['date'],sku,r['units'],r['lower'],r['upper'],True])
        return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="{sku}-practice-forecast.csv"','X-Export-Records':str(horizon)})
    return router
