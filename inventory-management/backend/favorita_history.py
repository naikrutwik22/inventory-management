"""Part B: one validated query contract for MongoDB and explicit source-CSV use."""
import calendar
from collections import OrderedDict
from contextlib import closing
import csv
import datetime as dt
import io
import json
import math
import re
import threading

SORT_FIELDS={'date','store_nbr','family','sales','onpromotion'}


class HistoricalSourceUnavailable(RuntimeError):pass


def valid_date(value,label):
    try:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',str(value)):raise ValueError()
        return dt.date.fromisoformat(value)
    except (TypeError,ValueError):raise ValueError(f'{label} must be a valid YYYY-MM-DD date')


def month_end(month):
    y,m=map(int,month.split('-'));return f'{month}-{calendar.monthrange(y,m)[1]:02d}'


def metadata_result(source,count,first,last,months,stores,families,missing=None):
    monthly=source['granularity']=='month'
    minimum=first+'-01' if monthly and first else first
    maximum=month_end(last) if monthly and last else last
    available={}
    for month in months:available.setdefault(month[:4],[]).append(int(month[5:7]))
    return {'source':source,'total_records':count,'first_date':first,'last_date':last,'min_date':minimum,'max_date':maximum,'years':sorted(available),'months_by_year':available,'months':months,'stores':stores,'store_count':len(stores),'families':families,'family_count':len(families),'promotion_available':not missing or missing.get('promotions',0)<count,'supported_aggregations':['month','year'] if monthly else ['day','week','month','year'],'missing_values':missing or {},'date_bounds_kind':'containing-month calendar bounds' if monthly else 'actual observed dates','unit':'sales volume (units / weight), not currency'}


def normalize(params,meta):
    p={k:str(v[-1] if isinstance(v,list) else v) for k,v in params.items() if v is not None and v!=[] and v!=''}
    aliases={'start':'start_date','end':'end_date','store':'store_nbr','promotion':'onpromotion','group':'aggregation','page_size':'limit','sort':'sort_by'}
    for old,new in aliases.items():
        if old in p and new not in p:p[new]=p[old]
    if not meta['min_date']:raise HistoricalSourceUnavailable('This historical source contains no dated records')
    p.setdefault('start_date',meta['min_date']);p.setdefault('end_date',meta['max_date'])
    for key in ['start_date','end_date']:
        value=valid_date(p[key],key).isoformat()
        if not meta['min_date']<=value<=meta['max_date']:raise ValueError(f'{key} is outside available coverage ({meta["min_date"]} to {meta["max_date"]})')
    if p['start_date']>p['end_date']:raise ValueError('Start date must be on or before end date')
    if p.get('year'):
        if p['year'] not in meta['years']:raise ValueError('Year is not available in this dataset')
        p['start_date']=max(p['start_date'],p['year']+'-01-01');p['end_date']=min(p['end_date'],p['year']+'-12-31')
    if p.get('month'):
        try:month=int(p['month'])
        except ValueError:raise ValueError('Month must be an integer')
        available=meta['months_by_year'].get(p.get('year'),list({m for values in meta['months_by_year'].values() for m in values}))
        if month not in available:raise ValueError('Month is unavailable in the selected year')
        p['month']=str(month)
    if p['start_date']>p['end_date']:raise ValueError('Selected year and date range do not overlap')
    p.setdefault('aggregation','month');p.setdefault('onpromotion','all');p.setdefault('order','desc');p.setdefault('sort_by','date');p.setdefault('page','1');p.setdefault('limit','50')
    if p['aggregation'] not in meta['supported_aggregations']:raise ValueError(f'Unsupported aggregation for {meta["source"]["granularity"]} records')
    if p['onpromotion'] not in ['all','yes','no']:raise ValueError('Promotion must be all, yes or no')
    if p['onpromotion']!='all' and not meta.get('promotion_available',True):raise ValueError('Promotion filtering is unavailable for this source')
    if p['order'] not in ['asc','desc']:raise ValueError('Order must be asc or desc')
    if p['sort_by'] not in SORT_FIELDS:raise ValueError('Invalid historical sort field')
    for key,lo,hi in [('page',1,10000000),('limit',1,100)]:
        try:
            if not lo<=int(p[key])<=hi:raise ValueError()
        except ValueError:raise ValueError(f'{key} must be an integer between {lo} and {hi}')
    p['stores']=[]
    raw=p.get('store_nbr','')
    if raw:
        try:p['stores']=sorted(set(int(s) for s in raw.split(',') if s.strip()))
        except ValueError:raise ValueError('Store selection must contain integer store numbers')
        if not p['stores'] or any(s not in {r['store_nbr'] for r in meta['stores']} for s in p['stores']):raise ValueError('A selected store is not present in the historical source')
    if p.get('family') and p['family'] not in meta['families']:raise ValueError('Selected family is not present in the historical source')
    if len(p.get('search',''))>150:raise ValueError('Search is limited to 150 characters')
    p['effective_start']=p['start_date'][:7] if meta['source']['granularity']=='month' else p['start_date']
    p['effective_end']=p['end_date'][:7] if meta['source']['granularity']=='month' else p['end_date']
    p['requested_aggregation']=p['aggregation']
    if p['aggregation']=='day' and (valid_date(p['end_date'],'end')-valid_date(p['start_date'],'start')).days>730:p['aggregation']='week'
    return p


def enrich(result,meta,p):
    summary=result['summary']
    for row in result['families']:
        row['share_pct']=row['sales']/summary['sales']*100 if summary['sales'] else 0
    lookup={r['store_nbr']:r for r in meta['stores']}
    result['stores']=[{**row,**(lookup.get(int(row['label']),{}) if row['label'] is not None else {})} for row in result['stores']]
    result.update({'source':meta['source'],'filters':{k:v for k,v in p.items() if k!='stores'},'selected_stores':[lookup[s] for s in p['stores']], 'aggregation':p['aggregation'],'requested_aggregation':p['requested_aggregation'],'note':('Monthly records select whole containing months; individual-day values cannot be recovered. ' if meta['source']['granularity']=='month' else '')+('The requested daily range exceeds 730 days; the chart uses weekly totals. Underlying records remain daily. ' if p['requested_aggregation']!=p['aggregation'] else '')+'Promotion groups mean any promotion activity in the stored observation. Sales are volume, not revenue. Observed differences are not proof of causal promotion effects.'})
    return result


class CsvHistoryRepository:
    """Actual train.csv rows queried server-side through the existing SQLite cache."""
    def __init__(self,engine=None):
        if engine is None:
            from favorita_explorer import explorer
            engine=explorer
        self.engine=engine;self.cached_meta=None;self.cache=OrderedDict();self.count_cache=OrderedDict();self.lock=threading.Lock();self.metadata_lock=threading.Lock()

    def metadata(self):
        if self.cached_meta:return self.cached_meta
        with self.metadata_lock:
            if self.cached_meta:return self.cached_meta
            # info is rebuilt with the SQLite cache whenever the CSV fingerprint changes.
            with closing(self.engine.connect()) as c:
                saved=c.execute("SELECT value FROM info WHERE key='history_metadata_v1'").fetchone()
                if saved:
                    self.cached_meta=json.loads(saved[0]);return self.cached_meta
            m=self.engine.metadata()
            with closing(self.engine.connect()) as c:
                months=[r[0] for r in c.execute('SELECT DISTINCT substr(date,1,7) FROM sales ORDER BY 1')]
                missing=dict(c.execute("SELECT SUM(date IS NULL) dates,SUM(store_nbr IS NULL) stores,SUM(family IS NULL OR family='') families,SUM(sales IS NULL) sales,SUM(onpromotion IS NULL) promotions FROM sales").fetchone())
                source={'name':'Original Favorita train.csv','kind':'genuine_source_csv','collection':None,'granularity':'day','storage':'local SQLite index of original CSV','is_synthetic':False}
                self.cached_meta=metadata_result(source,m['records'],m['min_date'],m['max_date'],months,m['stores'],m['families'],missing)
                c.execute("INSERT OR REPLACE INTO info(key,value) VALUES('history_metadata_v1',?)",(json.dumps(self.cached_meta),));c.commit()
            return self.cached_meta

    def where(self,p):
        parts=['date>=?','date<=?'];args=[p['effective_start'],p['effective_end']]
        if p['stores']:parts.append('store_nbr IN ('+','.join('?' for _ in p['stores'])+')');args.extend(p['stores'])
        if p.get('family'):parts.append('family=?');args.append(p['family'])
        if p.get('month'):parts.append("substr(date,6,2)=?");args.append(p['month'].zfill(2))
        if p['onpromotion']=='yes':parts.append('onpromotion>0')
        if p['onpromotion']=='no':parts.append('onpromotion=0')
        if p.get('search'):
            search=p['search'].strip();like='%'+search.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
            parts.append("(family LIKE ? ESCAPE '\\' OR date LIKE ? ESCAPE '\\' OR CAST(store_nbr AS TEXT)=? OR store_nbr IN (SELECT store_nbr FROM stores WHERE city LIKE ? ESCAPE '\\' OR state LIKE ? ESCAPE '\\'))");args.extend([like,like,search,like,like])
        return ' AND '.join(parts),args

    def records(self,p):
        where,args=self.where(p);limit=int(p['limit']);key=(where,tuple(args))
        with self.lock:total=self.count_cache.get(key)
        with closing(self.engine.connect()) as c:
            if total is None:
                total=c.execute('SELECT COUNT(*) FROM sales WHERE '+where,args).fetchone()[0]
                with self.lock:
                    self.count_cache[key]=total
                    if len(self.count_cache)>32:self.count_cache.popitem(last=False)
            pages=max(1,math.ceil(total/limit));page=min(int(p['page']),pages)
            rows=[dict(r) for r in c.execute(f'SELECT id source_id,date,store_nbr,family,sales,onpromotion FROM sales WHERE {where} ORDER BY {p["sort_by"]} {p["order"].upper()},id LIMIT ? OFFSET ?',[*args,limit,(page-1)*limit])]
        return {'rows':rows,'total':total,'page':page,'pages':pages,'limit':limit}

    def query(self,p):
        where,args=self.where(p);key=(where,tuple(args),p['aggregation'])
        with self.lock:cached=self.cache.get(key)
        if cached:return {**cached,'records':self.records(p)}
        bucket={'day':'date','week':"date(date, '-'||((CAST(strftime('%w',date) AS INTEGER)+6)%7)||' days')",'month':'substr(date,1,7)','year':'substr(date,1,4)'}[p['aggregation']]
        with closing(self.engine.connect()) as c:
            c.execute('CREATE TEMP TABLE selected AS SELECT id,date,store_nbr,family,sales,onpromotion FROM sales WHERE '+where,args)
            def rows(sql):return [dict(r) for r in c.execute(sql)]
            summary=rows('SELECT COUNT(*) records,COALESCE(SUM(sales),0) sales,AVG(sales) average_sales_per_record,COALESCE(SUM(onpromotion),0) promotion_count,COUNT(DISTINCT store_nbr) stores,COUNT(DISTINCT family) families,COUNT(DISTINCT date) observed_periods,MIN(date) first_date,MAX(date) last_date FROM selected')[0]
            trend=rows(f'SELECT {bucket} label,SUM(sales) sales,COUNT(*) records FROM selected GROUP BY label ORDER BY label')
            families=rows('SELECT family label,SUM(sales) sales,COUNT(*) records FROM selected GROUP BY family ORDER BY sales DESC,label')
            stores=rows('SELECT store_nbr label,SUM(sales) sales,COUNT(*) records FROM selected GROUP BY store_nbr ORDER BY sales DESC,label')
            promotion="CASE WHEN onpromotion IS NULL THEN 'Unknown promotion status' WHEN onpromotion>0 THEN 'With promotion activity' ELSE 'Without promotion activity' END"
            promotions=rows(f'SELECT {promotion} label,SUM(sales) sales,COUNT(*) records,AVG(sales) average_sales_per_record FROM selected GROUP BY label ORDER BY label')
            promo_trend=rows(f'SELECT {bucket} period,{promotion} promotion,SUM(sales) sales FROM selected GROUP BY period,promotion ORDER BY period,promotion')
            result={'summary':summary,'trends':trend,'families':families,'stores':stores,'promotions':promotions,'promotion_trends':promo_trend}
        with self.lock:
            self.cache[key]=result;self.count_cache[(where,tuple(args))]=summary['records']
            if len(self.count_cache)>32:self.count_cache.popitem(last=False)
            if len(self.cache)>8:self.cache.popitem(last=False)
        return {**result,'records':self.records(p)}

    def export_rows(self,p):
        where,args=self.where(p)
        with closing(self.engine.connect()) as c:
            cursor=c.execute('SELECT date,store_nbr,family,sales,onpromotion FROM sales WHERE '+where+' ORDER BY date,store_nbr,family,id',args)
            while True:
                batch=cursor.fetchmany(2000)
                if not batch:break
                yield from (dict(row) for row in batch)


class HistoricalExplorer:
    def __init__(self,repository):self.repo=repository
    def metadata(self):return self.repo.metadata()
    def params(self,p):return normalize(p,self.metadata())
    def summary(self,params):
        p=self.params(params);return enrich(self.repo.query(p),self.metadata(),p)
    def records(self,params):
        p=self.params(params);return {'source':self.metadata()['source'],'filters':{k:v for k,v in p.items() if k!='stores'},**self.repo.records(p)}
    def export_info(self,params):
        p=self.params(params);return {'source':self.metadata()['source'],'records':self.repo.records({**p,'limit':'1','page':'1'})['total'],'filters':{k:v for k,v in p.items() if k!='stores'}}
    def export_csv(self,params):
        p=self.params(params);buffer=io.StringIO();fields=['date','store_nbr','family','sales','onpromotion'];writer=csv.DictWriter(buffer,fieldnames=fields);writer.writeheader();yield buffer.getvalue();buffer.seek(0);buffer.truncate(0)
        for i,row in enumerate(self.repo.export_rows(p),1):
            writer.writerow({k:("'"+str(row[k]) if isinstance(row.get(k),str) and row[k].startswith(('=','+','-','@','\t','\r')) else row.get(k)) for k in fields})
            if i%2000==0:yield buffer.getvalue();buffer.seek(0);buffer.truncate(0)
        if buffer.tell():yield buffer.getvalue()
    def compare(self,kind,params):
        meta=self.metadata();base={k:v for k,v in params.items() if k not in ['year','month','start_date','end_date','start','end','page','limit']};windows=[]
        if kind in ['months','years']:
            for suffix in ['a','b']:
                value=str(params.get(('month_' if kind=='months' else 'year_')+suffix,''))
                available=meta['months'] if kind=='months' else meta['years']
                if value not in available:raise ValueError('Comparison period is unavailable in this source')
                first=value+'-01' if kind=='months' else value+'-01-01';last=month_end(value) if kind=='months' else value+'-12-31'
                windows.append((value,{**base,'start_date':max(first,meta['min_date']),'end_date':min(last,meta['max_date'])},first<meta['min_date'] or last>meta['max_date']))
        elif kind=='stores':
            base={k:v for k,v in params.items() if k not in ['store','store_nbr','store_a','store_b']}
            for suffix in ['a','b']:
                value=str(params.get('store_'+suffix,''));windows.append(('Store '+value,{**base,'store_nbr':value},False))
        else:raise ValueError('Unsupported comparison type')
        values=[]
        for label,query,partial in windows:
            result=self.summary(query);values.append({'label':label,'filters':result['filters'],'summary':result['summary'],'trends':result['trends'],'families':result['families'][:10],'partial_period':partial})
        a,b=(v['summary']['sales'] for v in values)
        return {'source':meta['source'],'type':kind,'a':values[0],'b':values[1],'difference':b-a,'change_pct':(b-a)/a*100 if a else None,'note':'Percentage change is undefined when baseline sales are zero. Periods are clipped to actual dataset coverage; check the partial-period flags and observation counts.'}
