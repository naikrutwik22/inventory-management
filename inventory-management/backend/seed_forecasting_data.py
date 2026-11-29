"""Build an isolated, reproducible SKU-level forecasting practice dataset.
No database connection or operational stock changes. All observations are simulated.
"""
import argparse,ast,csv,datetime as dt,hashlib,json,math,random
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'frontend'/'data'/'forecast-demo'
VERSION='forecast-practice-v1'
GROUPS=[
 ('Staples & Grains',['Brown Rice','Whole Wheat Flour','White Chickpeas','Rolled Oats','Red Lentils'],[('500 g',48),('1 kg',88),('2 kg',164),('5 kg',395)]),
 ('Edible Oils',['Sunflower Oil','Groundnut Oil','Mustard Oil','Rice Bran Oil','Sesame Oil'],[('200 ml',40),('500 ml',92),('1 L',175),('2 L',335)]),
 ('Dairy & Bakery',['Plain Yogurt','Cottage Cheese','Whole Wheat Bread','Salted Butter','Cheese Cubes'],[('100 g',35),('200 g',66),('400 g',125),('800 g',242)]),
 ('Snacks & Tea',['Roasted Peanuts','Trail Mix','Instant Coffee','Masala Tea','Multigrain Crackers'],[('100 g',48),('200 g',90),('400 g',172),('800 g',330)]),
 ('Spices & Masalas',['Turmeric Powder','Cumin Seeds','Coriander Powder','Garam Masala','Black Pepper'],[('50 g',28),('100 g',52),('200 g',98),('500 g',235)]),
 ('Home & Personal Care',['Laundry Powder','Dishwash Liquid','Handwash Refill','Floor Cleaner','Body Wash'],[('100 g / ml',32),('250 g / ml',72),('500 g / ml',138),('1 kg / L',265)]),
]

def catalogue():
    tree=ast.parse((ROOT/'backend'/'seed_products.py').read_text())
    node=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='DEMO_PRODUCTS' for t in n.targets))
    products=ast.literal_eval(node)
    for i,p in enumerate(products):
        p.update({'is_new':False,'is_demo':True,'data_source':'project_sample_catalogue','lead_time_days':2+i%6,'safety_days':3,'unit':'pack'})
    for gi,(category,names,packs) in enumerate(GROUPS):
        for ni,name in enumerate(names):
            for pi,(pack,price) in enumerate(packs):
                sku=f'FCT-{gi+1:02d}-{ni+1:02d}-{pi+1:02d}'
                products.append({'sku':sku,'name':f'Demo {name}','category':category,'pack_size':pack,'unit':'pack','unit_price':price,'cost_price':round(price*.78,2),'quantity':20+(gi*17+ni*7+pi*11)%100,'low_stock_threshold':12,'supplier':'Sample Forecasting Supplier','lead_time_days':2+(gi+pi)%6,'safety_days':3,'is_new':True,'is_demo':True,'data_source':'synthetic_forecasting_catalogue'})
    if len({p['sku'] for p in products})!=len(products):raise ValueError('Duplicate SKU in forecast catalogue')
    return products

def daily_series(product,dates,seed=8721):
    """Prices, demand, campaigns and stock constraints are all simulated."""
    rng=random.Random(f"{VERSION}:{seed}:{product['sku']}")
    base=rng.uniform(1.2,17);trend=rng.uniform(-.12,.30);phase=rng.uniform(0,2*math.pi);rows=[]
    for i,date in enumerate(dates):
        promo=rng.random()<.09;weekday=1.30 if date.weekday()>=5 else .94
        seasonal=1+.22*math.sin(2*math.pi*date.timetuple().tm_yday/365.25+phase)
        demand=max(0,round(base*weekday*seasonal*(1+trend*i/max(1,len(dates)-1))*(1.35 if promo else 1)+rng.gauss(0,max(1,base*.25))))
        available=max(0,round(demand*rng.uniform(.05,.65))) if rng.random()<.035 else demand+rng.randint(6,45)
        units=min(demand,available);price=round(product['unit_price']*(.9 if promo else 1),2)
        rows.append({'date':date.isoformat(),'units_sold':units,'onpromotion':int(promo),'unit_price':price,'available_units':available,'stockout':int(available<demand)})
    return rows

def validate_rows(rows):
    if len(rows)<112:raise ValueError('At least 112 daily observations are required')
    dates=[dt.date.fromisoformat(r['date']) for r in rows]
    if any((b-a).days!=1 for a,b in zip(dates,dates[1:])):raise ValueError('History must have unique, consecutive daily dates')
    for r in rows:
        if not isinstance(r['units_sold'],int) or r['units_sold']<0 or r['available_units']<r['units_sold'] or r['unit_price']<=0 or r['stockout'] not in [0,1] or r['onpromotion'] not in [0,1]:raise ValueError('Invalid daily observation')

def build(as_of=dt.date(2026,11,21),days=730,target=TARGET):
    if days<112:raise ValueError('Use at least 112 days for time-ordered validation and test windows')
    from forecast_baselines import report
    products=catalogue();dates=[as_of-dt.timedelta(days=days-i-1) for i in range(days)]
    target=Path(target);(target/'history').mkdir(parents=True,exist_ok=True)
    fields=['date','sku','units_sold','onpromotion','unit_price','available_units','stockout','is_demo']
    count=zero=promotions=stockouts=units=0;product_summaries=[]
    with (target/'daily-sales.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for product in products:
            rows=daily_series(product,dates);validate_rows(rows)
            for row in rows:
                writer.writerow({**row,'sku':product['sku'],'is_demo':True});count+=1;zero+=row['units_sold']==0;promotions+=row['onpromotion'];stockouts+=row['stockout'];units+=row['units_sold']
            forecast=report(rows,30)
            payload={'version':VERSION,'is_demo':True,'product':product,'daily':rows,'forecast':forecast}
            (target/'history'/(product['sku']+'.json')).write_text(json.dumps(payload,separators=(',',':')))
            product_summaries.append({**product,'days':days,'units_sold':sum(r['units_sold'] for r in rows),'stockout_days':sum(r['stockout'] for r in rows),'forecast_30d':round(sum(r['units'] for r in forecast['future']),2),'model':forecast['model'],'test_mae':forecast['test']['mae'],'test_wape_pct':forecast['test']['wape_pct']})
    summary={'version':VERSION,'is_demo':True,'generated_for':as_of.isoformat(),'products':len(products),'new_products':sum(p['is_new'] for p in products),'days_per_product':days,'daily_records':count,'first_date':dates[0].isoformat(),'last_date':dates[-1].isoformat(),'zero_sales_days':zero,'promotion_days':promotions,'stockout_days':stockouts,'units_sold':units,'categories':sorted({p['category'] for p in products}),'source_note':'Entirely synthetic SKU-level practice history and sample catalogue; not actual POS sales, not disaggregated Favorita data. Prices and stock are example values. Operational inventory and receipts are unchanged.','forecast_note':'Two transparent baselines; chronological validation chooses the model, a later untouched 28-day window reports test error. Forecast is refitted through the final observed day; future rows are never included in training.','database_written':False}
    (target/'catalogue.json').write_text(json.dumps({**summary,'catalogue':product_summaries},separators=(',',':')))
    with (target/'products.csv').open('w',newline='') as f:
        keys=['sku','name','category','pack_size','unit','unit_price','cost_price','quantity','lead_time_days','safety_days','is_new','is_demo'];writer=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');writer.writeheader();writer.writerows(products)
    (target/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--as-of',type=dt.date.fromisoformat,default=dt.date(2026,11,21));p.add_argument('--days',type=int,default=730);p.add_argument('--output',type=Path,default=TARGET);args=p.parse_args();print(json.dumps(build(args.as_of,args.days,args.output),indent=2))
