"""Import original daily CSV into a separate collection, preserving operational data.
Default is read-only audit. --import enables batched, insert-only upserts.
"""
import argparse,csv,datetime as dt,hashlib,json,math,os
from pathlib import Path
from pymongo import MongoClient,UpdateOne
from dotenv import load_dotenv
from favorita_explorer import DATA_DIR

def source_rows(path):
    with Path(path).open(newline='',encoding='utf-8-sig') as f:
        for number,row in enumerate(csv.DictReader(f),2):
            try:
                date=dt.datetime.strptime(row['date'],'%Y-%m-%d');store=int(row['store_nbr']);family=row['family'].strip();sales=float(row['sales']);promotion=int(row['onpromotion']);source_id=int(row['id'])
                if not family or store<1 or not math.isfinite(sales) or promotion<0:raise ValueError()
            except (KeyError,ValueError):raise ValueError(f'Invalid original CSV record at line {number}') from None
            yield {'_id':source_id,'date':date,'store_nbr':store,'family':family,'sales':sales,'onpromotion':promotion}

def protected_snapshot(db):
    result={}
    for name in ['products','sales','historical_sales','dataset_stores']:
        digest=hashlib.sha256();count=0
        for row in db[name].find({}).sort('_id',1):
            digest.update(json.dumps(row,sort_keys=True,default=str,separators=(',',':')).encode());count+=1
        result[name]={'count':count,'sha256':digest.hexdigest()}
    return result

def audit(db):
    result={}
    for name in ['historical_sales','favorita_daily_sales']:
        c=db[name];sample=c.find_one({});monthly=name=='historical_sales';date='month' if monthly else 'date';sales='total_sales' if monthly else 'sales';promo='total_onpromotion' if monthly else 'onpromotion'
        summary=list(c.aggregate([{'$group':{'_id':None,'count':{'$sum':1},'first':{'$min':'$'+date},'last':{'$max':'$'+date},'stores':{'$addToSet':'$store_nbr'},'families':{'$addToSet':'$family'},'sales_total':{'$sum':'$'+sales}}}]))
        duplicates=list(c.aggregate([{'$group':{'_id':{'date':'$'+date,'store':'$store_nbr','family':'$family'},'count':{'$sum':1}}},{'$match':{'count':{'$gt':1}}},{'$count':'groups'}],allowDiskUse=True))
        missing={k:c.count_documents({'$or':[{k:None},{k:''}]}) for k in [date,'store_nbr','family',sales,promo]}
        types=list(c.aggregate([{'$group':{'_id':{k:{'$type':'$'+k} for k in [date,'store_nbr','family',sales,promo]},'records':{'$sum':1}}}]))
        result[name]={'schema':sorted(sample or {}),'field_type_combinations':types,'granularity':'month' if monthly else 'day','summary':summary,'duplicate_groups':duplicates[0]['groups'] if duplicates else 0,'missing':missing,'indexes':list(c.list_indexes()) if sample else []}
    result['store_metadata']=db['dataset_stores'].count_documents({})
    result['available_collections']=db.list_collection_names()
    return result

def import_daily(db,path,batch_size=2000):
    # Validate the entire source before the first mutation, using bounded memory.
    expected=0;first=last=None;total=0;previous_id=-1;digest=hashlib.sha256()
    for row in source_rows(path):
        if row['_id']<=previous_id:raise ValueError('Original CSV IDs must be unique and in increasing source order; no database writes attempted')
        previous_id=row['_id'];expected+=1;first=min(first or row['date'],row['date']);last=max(last or row['date'],row['date']);total+=row['sales'];digest.update(json.dumps(row,sort_keys=True,default=str).encode())
    if not expected:raise ValueError('The source CSV is empty')
    fingerprint=digest.hexdigest();before=protected_snapshot(db);c=db['favorita_daily_sales'];markers=db['favorita_import_metadata'];marker=markers.find_one({'_id':'favorita_daily_sales'})
    if marker and marker.get('source_sha256')!=fingerprint:raise ValueError('Existing daily import belongs to a different source; no records changed')
    if c.count_documents({}) and not marker:raise ValueError('Unmanaged daily collection already exists; audit it before importing')
    if marker and marker.get('status')=='complete' and c.count_documents({})==expected:
        actual_digest=hashlib.sha256()
        for row in c.find({}).sort('_id',1):
            canonical={k:row.get(k) for k in ['_id','date','store_nbr','family','sales','onpromotion']}
            actual_digest.update(json.dumps(canonical,sort_keys=True,default=str).encode())
        if actual_digest.hexdigest()!=fingerprint:
            markers.update_one({'_id':'favorita_daily_sales'},{'$set':{'status':'verification_failed'}})
            raise RuntimeError('Previously imported records no longer match the original source')
        if protected_snapshot(db)!=before:raise RuntimeError('Protected collections changed during verification')
        return {'records':expected,'first':first,'last':last,'sales':total,'source_sha256':fingerprint,'protected_collections_unchanged':True,'skipped_already_verified_import':True}
    c.create_index([('date',1),('store_nbr',1),('family',1)],unique=True,name='daily_natural_key')
    c.create_index([('store_nbr',1),('date',1)],name='store_date');c.create_index([('family',1),('date',1)],name='family_date')
    markers.update_one({'_id':'favorita_daily_sales'},{'$set':{'status':'in_progress','source_sha256':fingerprint,'expected_records':expected}},upsert=True)
    batch=[]
    for row in source_rows(path):
        batch.append(UpdateOne({'_id':row['_id']},{'$setOnInsert':row},upsert=True))
        if len(batch)>=batch_size:c.bulk_write(batch,ordered=False);batch=[]
    if batch:c.bulk_write(batch,ordered=False)
    facts=list(c.aggregate([{'$group':{'_id':None,'count':{'$sum':1},'first':{'$min':'$date'},'last':{'$max':'$date'},'sales':{'$sum':'$sales'}}}]))[0]
    if facts['count']!=expected or facts['first']!=first or facts['last']!=last or not math.isclose(facts['sales'],total,rel_tol=1e-9,abs_tol=.01):raise RuntimeError('Daily import verification failed; source remains unavailable')
    actual_digest=hashlib.sha256()
    for row in c.find({}).sort('_id',1):
        canonical={k:row.get(k) for k in ['_id','date','store_nbr','family','sales','onpromotion']}
        actual_digest.update(json.dumps(canonical,sort_keys=True,default=str).encode())
    if actual_digest.hexdigest()!=fingerprint:raise RuntimeError('Daily record content differs from original CSV; source remains unavailable')
    after=protected_snapshot(db)
    if before!=after:raise RuntimeError('Protected collections changed during import; investigate concurrent writes')
    markers.update_one({'_id':'favorita_daily_sales'},{'$set':{'status':'complete','verified_at':dt.datetime.now(dt.timezone.utc),'records':expected,'first':first,'last':last,'protected_before':before,'protected_after':after}})
    return {'records':expected,'first':first,'last':last,'sales':total,'protected_collections_unchanged':before==after,'source_sha256':fingerprint}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--import',dest='write',action='store_true');parser.add_argument('--csv',type=Path,default=DATA_DIR/'train.csv');parser.add_argument('--report',type=Path,default=Path('favorita-mongo-audit.json'));args=parser.parse_args()
    load_dotenv(Path(__file__).parent/'.env')
    try:
        client=MongoClient(os.getenv('MONGODB_URI') or os.environ['MONGO_URI'],serverSelectionTimeoutMS=10000);db=client[os.getenv('MONGODB_DATABASE','inventory_management')];client.admin.command('ping')
        result={'before':audit(db)}
        if args.write:result['import']=import_daily(db,args.csv);result['after']=audit(db)
        args.report.write_text(json.dumps(result,indent=2,default=str));print('Audit saved:',args.report)
    except Exception as exc:
        print(f'Favorita operation could not complete ({type(exc).__name__}). Check database access and the local configuration.');raise SystemExit(1)
if __name__=='__main__':main()
