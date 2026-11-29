"""MongoDB aggregation repository for real daily or existing monthly Favorita data."""
import datetime as dt
import math
import re
import time
from favorita_history import HistoricalSourceUnavailable,metadata_result


class MongoHistoryRepository:
    def __init__(self,db):
        self.db=db;self.cached_meta=None;self.metadata_at=0;self.collection=None;self.monthly=False;self.date_string=False

    def choose_source(self):
        if self.db is None:raise HistoricalSourceUnavailable('MongoDB is not configured in this preview. Select Original source CSV for genuine daily source data.')
        daily=self.db['favorita_daily_sales'].find_one({})
        marker=self.db['favorita_import_metadata'].find_one({'_id':'favorita_daily_sales'})
        if daily and (not marker or marker.get('status')=='complete'):
            self.collection=self.db['favorita_daily_sales'];sample=daily;self.monthly=False;self.date_string=isinstance(sample.get('date'),str)
            if not isinstance(sample.get('date'),(str,dt.datetime)):raise HistoricalSourceUnavailable('Daily collection has no supported date field; run the audit before using it')
        else:
            self.collection=self.db['historical_sales'];sample=self.collection.find_one({});self.monthly=True
            if sample and not re.fullmatch(r'\d{4}-\d{2}',str(sample.get('month',''))):raise HistoricalSourceUnavailable('Historical schema differs from the audited monthly format. Review the audit.')
        self.date_field='month' if self.monthly else 'date';self.sales_field='total_sales' if self.monthly else 'sales';self.promo_field='total_onpromotion' if self.monthly else 'onpromotion'
        return sample

    @staticmethod
    def numeric(field):return {'$convert':{'input':'$'+field,'to':'double','onError':None,'onNull':None}}

    def projection(self):
        date={'$convert':{'input':'$date','to':'date','onError':None,'onNull':None}}
        normalized_date='$month' if self.monthly else {'$dateToString':{'date':date,'format':'%Y-%m-%d','timezone':'UTC','onNull':None}}
        return {'$project':{'_id':0,'source_id':{'$toString':'$_id'},'date':normalized_date,'store_nbr':{'$convert':{'input':'$store_nbr','to':'int','onError':None,'onNull':None}},'family':'$family','sales':self.numeric(self.sales_field),'onpromotion':self.numeric(self.promo_field)}}

    def metadata(self):
        if self.cached_meta and time.monotonic()-self.metadata_at<60:return self.cached_meta
        self.choose_source()
        facets={'summary':[{'$group':{'_id':None,'count':{'$sum':1},'missing_dates':{'$sum':{'$cond':[{'$eq':[{'$ifNull':['$date',None]},None]},1,0]}},'missing_sales':{'$sum':{'$cond':[{'$eq':['$sales',None]},1,0]}},'missing_promotions':{'$sum':{'$cond':[{'$eq':['$onpromotion',None]},1,0]}},'missing_stores':{'$sum':{'$cond':[{'$eq':['$store_nbr',None]},1,0]}},'missing_families':{'$sum':{'$cond':[{'$in':[{'$ifNull':['$family',None]},[None,'']]},1,0]}}}}],
                'coverage':[{'$match':{'date':{'$ne':None}}},{'$group':{'_id':None,'first':{'$min':'$date'},'last':{'$max':'$date'},'stores':{'$addToSet':'$store_nbr'},'families':{'$addToSet':'$family'}}}],
                'months':[{'$match':{'date':{'$ne':None}}},{'$group':{'_id':{'$substrBytes':['$date',0,7]}}},{'$sort':{'_id':1}}]}
        result=list(self.collection.aggregate([self.projection(),{'$facet':facets}],allowDiskUse=True,maxTimeMS=60000))[0]
        summary=result['summary'][0] if result['summary'] else {'count':0};coverage=result['coverage'][0] if result['coverage'] else {}
        metadata={r['store_nbr']:r for r in self.db['dataset_stores'].find({},{'_id':0}) if 'store_nbr' in r}
        stores=[metadata.get(s,{'store_nbr':s}) for s in sorted(s for s in coverage.get('stores',[]) if s is not None)]
        families=sorted(s for s in coverage.get('families',[]) if isinstance(s,str) and s)
        source={'name':'Favorita monthly MongoDB aggregates' if self.monthly else 'Favorita original daily MongoDB records','kind':'mongodb_historical','collection':'historical_sales' if self.monthly else 'favorita_daily_sales','granularity':'month' if self.monthly else 'day','storage':'MongoDB','is_synthetic':False}
        self.cached_meta=metadata_result(source,summary['count'],coverage.get('first'),coverage.get('last'),[r['_id'] for r in result['months']],stores,families,{k:summary.get('missing_'+k,0) for k in ['dates','sales','promotions','stores','families']});self.metadata_at=time.monotonic();return self.cached_meta

    def pipeline(self,p):
        bounds={'$gte':p['effective_start'],'$lte':p['effective_end']}
        if not self.monthly and not self.date_string:bounds={'$gte':dt.datetime.fromisoformat(p['start_date']),'$lt':dt.datetime.fromisoformat(p['end_date'])+dt.timedelta(days=1)}
        elif not self.monthly:bounds={'$gte':p['start_date'],'$lt':(dt.date.fromisoformat(p['end_date'])+dt.timedelta(days=1)).isoformat()}
        match={self.date_field:bounds}
        if p['stores']:match['store_nbr']={'$in':p['stores']}
        if p.get('family'):match['family']=p['family']
        stages=[{'$match':match},self.projection()]
        more={'date':{'$ne':None}}
        if p.get('month'):more['date']={'$regex':r'^\d{4}-'+p['month'].zfill(2)}
        if p['onpromotion']=='yes':more['onpromotion']={'$gt':0}
        if p['onpromotion']=='no':more['onpromotion']=0
        if p.get('search'):
            q=p['search'].strip();regex={'$regex':re.escape(q),'$options':'i'};choices=[{'family':regex},{'date':regex}]
            if q.isdigit():choices.append({'store_nbr':int(q)})
            locations=[r['store_nbr'] for r in self.metadata()['stores'] if q.casefold() in ' '.join(str(r.get(k,'')) for k in ['city','state']).casefold()]
            if locations:choices.append({'store_nbr':{'$in':locations}})
            more['$or']=choices
        stages.append({'$match':more});return stages

    def records(self,p):
        limit=int(p['limit']);base=self.pipeline(p)
        counts=list(self.collection.aggregate(base+[{'$count':'count'}],maxTimeMS=60000));total=counts[0]['count'] if counts else 0
        pages=max(1,math.ceil(total/limit));page=min(int(p['page']),pages)
        sort={p['sort_by']:1 if p['order']=='asc' else -1,'source_id':1}
        rows=list(self.collection.aggregate(base+[{'$sort':sort},{'$skip':(page-1)*limit},{'$limit':limit}],allowDiskUse=True,maxTimeMS=60000))
        return {'rows':rows,'total':total,'page':page,'pages':pages,'limit':limit}

    def query(self,p):
        def grouped(key):return [{'$group':{'_id':key,'sales':{'$sum':'$sales'},'records':{'$sum':1},'average_sales_per_record':{'$avg':'$sales'}}}]
        bucket='$date' if p['aggregation']=='day' else {'$substrBytes':['$date',0,7]} if p['aggregation']=='month' else {'$substrBytes':['$date',0,4]} if p['aggregation']=='year' else {'$dateToString':{'date':{'$dateFromString':{'dateString':'$date','format':'%Y-%m-%d','timezone':'UTC'}},'format':'%G-W%V','timezone':'UTC'}}
        promo={'$switch':{'branches':[{'case':{'$eq':['$onpromotion',None]},'then':'Unknown promotion status'},{'case':{'$gt':['$onpromotion',0]},'then':'With promotion activity'}],'default':'Without promotion activity'}}
        facets={'summary':[{'$group':{'_id':None,'records':{'$sum':1},'sales':{'$sum':'$sales'},'average_sales_per_record':{'$avg':'$sales'},'promotion_count':{'$sum':'$onpromotion'},'stores_set':{'$addToSet':'$store_nbr'},'families_set':{'$addToSet':'$family'},'dates_set':{'$addToSet':'$date'},'first_date':{'$min':'$date'},'last_date':{'$max':'$date'}}}],
                'trends':grouped(bucket)+[{'$sort':{'_id':1}}], 'families':grouped('$family')+[{'$sort':{'sales':-1,'_id':1}}], 'stores':grouped('$store_nbr')+[{'$sort':{'sales':-1,'_id':1}}],
                'promotions':grouped(promo)+[{'$sort':{'_id':1}}], 'promotion_trends':grouped({'period':bucket,'promotion':promo})+[{'$sort':{'_id.period':1}}]}
        result=list(self.collection.aggregate(self.pipeline(p)+[{'$facet':facets}],allowDiskUse=True,maxTimeMS=60000))[0]
        summary=result['summary'][0] if result['summary'] else {'records':0,'sales':0,'promotion_count':0,'average_sales_per_record':None,'first_date':None,'last_date':None,'stores_set':[],'families_set':[],'dates_set':[]}
        summary.pop('_id',None)
        for key,field in [('stores','stores_set'),('families','families_set'),('observed_periods','dates_set')]:summary[key]=len([v for v in summary.pop(field) if v is not None])
        def clean(row):return {('label' if k=='_id' else k):v for k,v in row.items()}
        return {'summary':summary,**{key:[clean(row) for row in result[key]] for key in ['trends','families','stores','promotions']},'promotion_trends':[{'period':r['_id']['period'],'promotion':r['_id']['promotion'],'sales':r['sales']} for r in result['promotion_trends']],'records':self.records(p)}

    def export_rows(self,p):
        cursor=self.collection.aggregate(self.pipeline(p)+[{'$sort':{'date':1,'store_nbr':1,'family':1,'source_id':1}}],allowDiskUse=True,batchSize=2000)
        try:yield from cursor
        finally:cursor.close()
