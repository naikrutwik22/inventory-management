"""Isolated SQLite presentation sandbox. Never connects to or modifies MongoDB."""
from contextlib import contextmanager
import datetime as dt
from decimal import Decimal,ROUND_HALF_UP
import json,sqlite3,uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='presentation-v1'

def money(n):return float(Decimal(str(n)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))

class PresentationStore:
    def __init__(self,path=None,data_dir=None):
        self.path=Path(path) if path else ROOT/'backend'/'.analytics-cache'/'presentation.sqlite3'
        self.data_dir=Path(data_dir) if data_dir else ROOT/'frontend'/'data'
        self.path.parent.mkdir(parents=True,exist_ok=True);self.initialize()

    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=15);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON')
        try:yield c
        finally:c.close()

    def initialize(self,reset=False):
        products=json.loads((self.data_dir/'forecast-demo'/'catalogue.json').read_text())['catalogue']
        receipts=json.loads((self.data_dir/'analytics-demo-sales.json').read_text())['receipts']
        with self.connect() as c:
            c.execute('PRAGMA journal_mode=WAL');c.executescript('CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE IF NOT EXISTS products(id TEXT PRIMARY KEY,sku TEXT UNIQUE NOT NULL,doc TEXT NOT NULL); CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,date TEXT NOT NULL,doc TEXT NOT NULL); CREATE INDEX IF NOT EXISTS receipt_date ON receipts(date); CREATE TABLE IF NOT EXISTS activities(id TEXT PRIMARY KEY,date TEXT,doc TEXT); CREATE TABLE IF NOT EXISTS purchase_orders(id TEXT PRIMARY KEY,date TEXT NOT NULL,doc TEXT NOT NULL); CREATE INDEX IF NOT EXISTS purchase_order_date ON purchase_orders(date);')
            c.execute('BEGIN IMMEDIATE')
            if c.execute("SELECT value FROM metadata WHERE key='version'").fetchone() and not reset:c.commit();return
            if reset:
                for name in ['products','receipts','activities','purchase_orders','metadata']:c.execute('DELETE FROM '+name)
            for p in products:
                p={**p,'_id':'demo-catalog:'+p['sku'],'source':'Local presentation sample catalogue','is_demo':True}
                c.execute('INSERT INTO products VALUES(?,?,?)',(p['_id'],p['sku'],json.dumps(p)))
            for r in receipts:c.execute('INSERT INTO receipts VALUES(?,?,?)',(r['_id'],r['created_at'],json.dumps(r)))
            c.execute('INSERT INTO metadata VALUES(?,?)',('version',VERSION));c.commit()

    def products(self):
        with self.connect() as c:return [json.loads(r['doc']) for r in c.execute('SELECT doc FROM products ORDER BY sku')]
    def receipts(self):
        with self.connect() as c:return [json.loads(r['doc']) for r in c.execute('SELECT doc FROM receipts ORDER BY date DESC,id')]
    def product(self,pid):
        with self.connect() as c:
            r=c.execute('SELECT doc FROM products WHERE id=?',(pid,)).fetchone()
            if not r:raise KeyError('Sample product not found')
            return json.loads(r['doc'])
    def activity(self,c,kind,message):
        doc={'_id':uuid.uuid4().hex,'type':kind,'title':message,'description':message,'timestamp':dt.datetime.now(dt.timezone.utc).isoformat(),'is_demo':True}
        c.execute('INSERT INTO activities VALUES(?,?,?)',(doc['_id'],doc['timestamp'],json.dumps(doc)))
    def save_product(self,values,pid=None):
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            if pid:
                r=c.execute('SELECT doc FROM products WHERE id=?',(pid,)).fetchone()
                if not r:raise KeyError('Sample product not found')
                doc=json.loads(r['doc'])
            else:doc={'_id':'demo-product:'+uuid.uuid4().hex,'created_at':dt.datetime.now(dt.timezone.utc).isoformat()}
            doc.update(values);doc.update({'is_demo':True,'source':'Local presentation sample catalogue','updated_at':dt.datetime.now(dt.timezone.utc).isoformat()})
            try:c.execute('INSERT INTO products VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET sku=excluded.sku,doc=excluded.doc',(doc['_id'],doc['sku'],json.dumps(doc)))
            except sqlite3.IntegrityError:raise ValueError('A sample product with this SKU already exists') from None
            self.activity(c,'product_updated' if pid else 'product_created','Sample product saved: '+doc['name']);c.commit();return doc
    def delete_product(self,pid):
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE');result=c.execute('DELETE FROM products WHERE id=?',(pid,))
            if not result.rowcount:raise KeyError('Sample product not found')
            self.activity(c,'product_deleted','Sample product removed');c.commit();return {'deleted':True,'is_demo':True}
    def sale(self,values):
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE');items=[];subtotal=Decimal(0);cost=Decimal(0);requested={}
            for item in values['items']:
                pid=item.get('productId') or item.get('product_id')
                requested[pid]=requested.get(pid,0)+item['qty']
            for pid,qty in requested.items():
                r=c.execute('SELECT doc FROM products WHERE id=?',(pid,)).fetchone()
                if not r:raise ValueError('A selected sample product no longer exists')
                p=json.loads(r['doc'])
                if qty>p['quantity']:raise ValueError('Insufficient sample stock for '+p['name'])
                price=Decimal(str(p['unit_price']));line=price*qty;line_cost=Decimal(str(p.get('cost_price',0)))*qty;subtotal+=line;cost+=line_cost
                items.append({'product_id':pid,'sku':p['sku'],'name':p['name'],'category':p['category'],'qty':qty,'price':float(price),'cost_price':p.get('cost_price',0),'subtotal':money(line),'unit':p.get('unit','pack'),'cost_source':'sample_sale_time_snapshot'})
                p['quantity']-=qty;c.execute('UPDATE products SET doc=? WHERE id=?',(json.dumps(p),pid))
            discount=Decimal(str(values.get('discount',0)))
            if discount>subtotal:raise ValueError('Discount cannot exceed the sample receipt subtotal')
            now=dt.datetime.now(dt.timezone.utc).isoformat();uid=uuid.uuid4().hex
            receipt={'_id':'demo-sale:'+uid,'invoice_id':'DEMO-'+uid[:10].upper(),'is_demo':True,'data_source':'local_presentation_transaction','created_at':now,'items':items,'customer':values.get('customer_name') or values.get('customer') or 'Sample customer','payment_mode':values.get('payment_mode','Cash'),'subtotal':money(subtotal),'discount':money(discount),'total':money(subtotal-discount),'simulated_cost':money(cost),'simulated_net_gross_profit':money(subtotal-discount-cost)}
            c.execute('INSERT INTO receipts VALUES(?,?,?)',(receipt['_id'],now,json.dumps(receipt)));self.activity(c,'sale_completed','Sample receipt recorded: '+receipt['invoice_id']);c.commit();return receipt
    def activities(self):
        with self.connect() as c:return [json.loads(r['doc']) for r in c.execute('SELECT doc FROM activities ORDER BY date DESC LIMIT 30')]
    def save_purchase_order(self,values):
        doc={**values,'is_demo':True,'source':'Local presentation sample inventory'}
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            c.execute('INSERT INTO purchase_orders VALUES(?,?,?)',(doc['_id'],doc['created_at'],json.dumps(doc)))
            self.activity(c,'purchase_order_approved','Purchase order approved: '+doc['order_id'])
            c.commit();return doc
    def purchase_orders(self,limit=50):
        with self.connect() as c:
            return [json.loads(r['doc']) for r in c.execute('SELECT doc FROM purchase_orders ORDER BY date DESC LIMIT ?',(limit,))]
    def status(self):
        with self.connect() as c:
            return {'mode':'presentation','is_demo':True,'database':'isolated local SQLite sandbox','mongodb_used':False,'products':c.execute('SELECT count(*) FROM products').fetchone()[0],'receipts':c.execute('SELECT count(*) FROM receipts').fetchone()[0]}
