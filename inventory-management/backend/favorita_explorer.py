"""Read-only exploration of the original Favorita CSVs; no third-party dependencies.

The disposable SQLite cache is rebuilt when source files change. Store-day
transactions and oil prices are context, never multiplied by family-level rows.
"""
import calendar
import csv
import datetime as dt
import io
import json
import math
import os
from pathlib import Path
import sqlite3
import threading
from collections import OrderedDict


DATA_DIR = Path(__file__).parent / "data" / "store-sales-time-series-forecasting"
CACHE_DIR = Path(__file__).parent / ".analytics-cache"
CSV_FIELDS = ["id", "date", "store_nbr", "family", "sales", "onpromotion", "city", "state", "type", "cluster"]


class FavoritaExplorer:
    def __init__(self, data_dir=DATA_DIR, cache_dir=CACHE_DIR):
        self.data_dir, self.cache_dir = Path(data_dir), Path(cache_dir)
        self.path = self.cache_dir / "favorita-v1.sqlite3"
        self.lock = threading.Lock()
        self.ready = False
        self.meta = None
        self.results_cache = OrderedDict()
        self.cache_lock = threading.Lock()

    def connect(self):
        self.prepare()
        conn = sqlite3.connect(self.path, timeout=60)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA temp_store=MEMORY")
        return conn

    def prepare(self):
        if self.ready:
            return
        with self.lock:
            if self.ready:
                return
            required = [self.data_dir / f"{n}.csv" for n in ["train", "stores"]]
            if not all(p.exists() for p in required):
                raise FileNotFoundError(f"Add Favorita train.csv and stores.csv to {self.data_dir}")
            sources = sorted(self.data_dir.glob("*.csv"))
            fingerprint = json.dumps([(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sources])
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                with sqlite3.connect(self.path) as conn:
                    try:
                        if conn.execute("SELECT value FROM info WHERE key='fingerprint'").fetchone()[0] == fingerprint:
                            self.ready = True
                            return
                    except (sqlite3.Error, TypeError):
                        pass
            temporary = self.path.with_suffix(".building")
            temporary.unlink(missing_ok=True)
            conn = sqlite3.connect(temporary)
            try:
                conn.executescript("""
                    PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
                    CREATE TABLE sales(id INTEGER PRIMARY KEY, date TEXT, store_nbr INTEGER,
                        family TEXT, sales REAL, onpromotion INTEGER);
                    CREATE TABLE stores(store_nbr INTEGER PRIMARY KEY,city TEXT,state TEXT,type TEXT,cluster INTEGER);
                    CREATE TABLE oil(date TEXT PRIMARY KEY, price REAL);
                    CREATE TABLE transactions(date TEXT,store_nbr INTEGER,transactions INTEGER,PRIMARY KEY(date,store_nbr));
                    CREATE TABLE holidays(date TEXT,type TEXT,locale TEXT,locale_name TEXT,description TEXT);
                    CREATE TABLE info(key TEXT PRIMARY KEY,value TEXT);
                """)
                with required[0].open(newline="", encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    batch = []
                    for row in reader:
                        batch.append((int(row["id"]), row["date"], int(row["store_nbr"]), row["family"], float(row["sales"]), int(row["onpromotion"])))
                        if len(batch) == 10000:
                            conn.executemany("INSERT INTO sales VALUES(?,?,?,?,?,?)", batch)
                            batch.clear()
                    conn.executemany("INSERT INTO sales VALUES(?,?,?,?,?,?)", batch)
                with required[1].open(newline="", encoding="utf-8-sig") as f:
                    conn.executemany("INSERT INTO stores VALUES(?,?,?,?,?)", [(int(r["store_nbr"]),r["city"],r["state"],r["type"],int(r["cluster"])) for r in csv.DictReader(f)])
                for name in ["oil", "transactions", "holidays_events"]:
                    path = self.data_dir / f"{name}.csv"
                    if not path.exists():
                        continue
                    with path.open(newline="", encoding="utf-8-sig") as f:
                        rows = list(csv.DictReader(f))
                    if name == "oil":
                        conn.executemany("INSERT INTO oil VALUES(?,?)", [(r["date"],float(r["dcoilwtico"])) for r in rows if r["dcoilwtico"]])
                    elif name == "transactions":
                        conn.executemany("INSERT INTO transactions VALUES(?,?,?)", [(r["date"],int(r["store_nbr"]),int(r["transactions"])) for r in rows])
                    else:
                        conn.executemany("INSERT INTO holidays VALUES(?,?,?,?,?)", [(r["date"],r["type"],r["locale"],r["locale_name"],r["description"]) for r in rows if r["transferred"].lower() != "true"])
                conn.executescript("""
                    CREATE INDEX sales_date ON sales(date);
                    CREATE INDEX sales_store_date ON sales(store_nbr,date);
                    CREATE INDEX sales_family_date ON sales(family,date);
                    CREATE INDEX holidays_date ON holidays(date);
                """)
                conn.execute("INSERT INTO info VALUES('fingerprint',?)", (fingerprint,))
                conn.commit()
            finally:
                conn.close()
            os.replace(temporary, self.path)
            self.ready = True

    def metadata(self):
        if self.meta:
            return self.meta
        with self.connect() as conn:
            bounds = dict(conn.execute("SELECT MIN(date) min_date,MAX(date) max_date,COUNT(*) records FROM sales").fetchone())
            stores = [dict(r) for r in conn.execute("SELECT * FROM stores ORDER BY store_nbr")]
            families = [r[0] for r in conn.execute("SELECT DISTINCT family FROM sales ORDER BY family")]
            context = {n: conn.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] > 0 for n in ["oil", "transactions", "holidays"]}
        self.meta = {**bounds, "stores": stores, "families": families, "source": "Favorita training data · Ecuador", "granularity": "daily", "context": context}
        return self.meta

    @staticmethod
    def normalize(params):
        """Accept dicts or parse_qs-style lists and reject invalid values early."""
        p = {k: str(v[-1]) if isinstance(v, list) else str(v) for k, v in params.items() if v is not None and v != [] and v != ""}
        for key in ["start", "end"]:
            if p.get(key):
                try:
                    p[key] = dt.date.fromisoformat(p[key]).isoformat()
                except ValueError:
                    raise ValueError(f"{key} must be a date in YYYY-MM-DD format")
        if p.get("start") and p.get("end") and p["start"] > p["end"]:
            raise ValueError("Start date must be on or before end date")
        enums = {"group": ["day", "week", "month", "quarter", "year"], "metric": ["sales", "onpromotion", "average", "records"], "rank_by": ["family", "store", "city", "state", "type", "cluster"], "direction": ["asc", "desc"], "table_direction": ["asc", "desc"], "promotion": ["all", "yes", "no"], "holiday": ["all", "yes", "no"], "zero": ["all", "exclude", "only"], "compare": ["none", "previous", "year"], "sort": CSV_FIELDS}
        for key, allowed in enums.items():
            if p.get(key) and p[key] not in allowed:
                raise ValueError(f"Invalid {key}")
        for key in ["min_sales", "max_sales", "min_promo", "max_promo", "min_oil", "max_oil", "min_transactions", "max_transactions"]:
            if p.get(key):
                try:
                    number = float(p[key])
                    if not math.isfinite(number) or number < 0:
                        raise ValueError()
                except ValueError:
                    raise ValueError(f"{key} must be a finite non-negative number")
        for low, high in [("min_sales", "max_sales"), ("min_promo", "max_promo"), ("min_oil", "max_oil"), ("min_transactions", "max_transactions")]:
            if p.get(low) and p.get(high) and float(p[low]) > float(p[high]):
                raise ValueError(f"{low} must not exceed {high}")
        for key, lo, hi in [("page", 1, 1000000), ("page_size", 1, 100), ("top", 1, 54)]:
            if p.get(key):
                try:
                    n = int(p[key])
                    if not lo <= n <= hi:
                        raise ValueError()
                except ValueError:
                    raise ValueError(f"{key} must be an integer between {lo} and {hi}")
        return p

    def where(self, p):
        clauses, args = [], []
        for key, op in [("start", ">="), ("end", "<=")]:
            if p.get(key):
                clauses.append(f"s.date {op} ?")
                args.append(p[key])
        for key, column in [("stores", "s.store_nbr"), ("families", "s.family"), ("cities", "m.city"), ("states", "m.state"), ("types", "m.type"), ("clusters", "m.cluster"), ("weekdays", "CAST(strftime('%w',s.date) AS INTEGER)"), ("months", "CAST(strftime('%m',s.date) AS INTEGER)")]:
            if p.get(key):
                values = p[key].split("|")
                clauses.append(f"{column} IN ({','.join('?' for _ in values)})")
                args.extend(values)
        for key, col, op in [("min_sales", "s.sales", ">="), ("max_sales", "s.sales", "<="), ("min_promo", "s.onpromotion", ">="), ("max_promo", "s.onpromotion", "<="), ("min_oil", "o.price", ">="), ("max_oil", "o.price", "<="), ("min_transactions", "t.transactions", ">="), ("max_transactions", "t.transactions", "<=")]:
            if p.get(key):
                clauses.append(f"{col} {op} ?")
                args.append(float(p[key]))
        if p.get("promotion") in ["yes", "no"]:
            clauses.append("s.onpromotion > 0" if p["promotion"] == "yes" else "s.onpromotion = 0")
        if p.get("zero") in ["exclude", "only"]:
            clauses.append("s.sales > 0" if p["zero"] == "exclude" else "s.sales = 0")
        if p.get("holiday") in ["yes", "no"]:
            exists = "EXISTS(SELECT 1 FROM holidays h WHERE h.date=s.date AND (h.locale='National' OR (h.locale='Regional' AND h.locale_name=m.state) OR (h.locale='Local' AND h.locale_name=m.city)))"
            clauses.append(exists if p["holiday"] == "yes" else f"NOT {exists}")
        if p.get("search", "").strip():
            clauses.append("(s.family LIKE ? ESCAPE '\\' OR m.city LIKE ? ESCAPE '\\' OR m.state LIKE ? ESCAPE '\\' OR CAST(s.store_nbr AS TEXT)=?)")
            search = p["search"].strip()
            like = "%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            args.extend([like, like, like, search])
        return " AND ".join(clauses) or "1=1", args

    @staticmethod
    def source_sql():
        return "sales s JOIN stores m ON m.store_nbr=s.store_nbr LEFT JOIN oil o ON o.date=s.date LEFT JOIN transactions t ON t.date=s.date AND t.store_nbr=s.store_nbr"

    @staticmethod
    def bucket(group):
        return {"day": "date", "week": "date(date, '-' || ((CAST(strftime('%w',date) AS INTEGER)+6)%7) || ' days')", "month": "substr(date,1,7)", "quarter": "substr(date,1,4)||'-Q'||CAST((CAST(strftime('%m',date) AS INTEGER)+2)/3 AS INTEGER)", "year": "substr(date,1,4)"}[group]

    @staticmethod
    def metric_sql(metric):
        return {"sales": "SUM(sales)", "onpromotion": "SUM(onpromotion)", "average": "AVG(sales)", "records": "COUNT(*)"}[metric]

    def dashboard(self, params):
        p = self.normalize(params)
        meta = self.metadata()
        p.setdefault("start", meta["min_date"])
        p.setdefault("end", meta["max_date"])
        cache_key = json.dumps({k: v for k, v in p.items() if k not in ["page", "page_size", "sort", "table_direction"]}, sort_keys=True)
        with self.cache_lock:
            cached = self.results_cache.get(cache_key)
            if cached:
                self.results_cache.move_to_end(cache_key)
        if cached:
            return {**cached, "filters": p, "table": self.observations(p, cached["summary"]["records"])}
        where, args = self.where(p)
        group, metric = p.get("group", "month"), p.get("metric", "sales")
        expr, bucket = self.metric_sql(metric), self.bucket(group)
        conn = self.connect()
        try:
            conn.execute(f"CREATE TEMP TABLE selected AS SELECT s.*,m.city,m.state,m.type,m.cluster,o.price,t.transactions FROM {self.source_sql()} WHERE {where}", args)
            def rows(sql, values=()):
                return [dict(r) for r in conn.execute(sql, values)]
            summary = rows("SELECT COUNT(*) records,COALESCE(SUM(sales),0) sales,COALESCE(SUM(onpromotion),0) onpromotion,COALESCE(AVG(sales),0) average,COUNT(DISTINCT store_nbr) stores,COUNT(DISTINCT family) families,COUNT(DISTINCT date) days,MIN(date) first_date,MAX(date) last_date,SUM(CASE WHEN sales=0 THEN 1 ELSE 0 END) zero_records FROM selected")[0]
            trend = rows(f"SELECT {bucket} label,{expr} value,SUM(sales) sales,SUM(onpromotion) onpromotion,COUNT(*) records FROM selected GROUP BY label ORDER BY label")
            rank_by = p.get("rank_by", "family")
            rank_col = {"family": "family", "store": "store_nbr", "city": "city", "state": "state", "type": "type", "cluster": "cluster"}[rank_by]
            ranking = rows(f"SELECT CAST({rank_col} AS TEXT) label,{expr} value,COUNT(*) records,SUM(sales) sales,SUM(onpromotion) onpromotion FROM selected GROUP BY {rank_col} ORDER BY value {p.get('direction','desc').upper()},label LIMIT ?", (int(p.get("top", 10)),))
            families = rows(f"SELECT family label,{expr} value FROM selected GROUP BY family ORDER BY value DESC")
            weekdays = rows(f"SELECT CAST(strftime('%w',date) AS INTEGER) weekday,SUM(sales) sales,SUM(onpromotion) onpromotion,COUNT(*) records,COUNT(DISTINCT date) days FROM selected GROUP BY weekday")
            seasonal = rows(f"SELECT substr(date,1,4) year,CAST(strftime('%m',date) AS INTEGER) month,{expr} value,COUNT(DISTINCT date) days FROM selected GROUP BY year,month ORDER BY year,month")
            promotions = rows("SELECT CASE WHEN onpromotion>0 THEN 'With promotions' ELSE 'Without promotions' END label,COUNT(*) records,SUM(sales) sales,AVG(sales) average FROM selected GROUP BY label ORDER BY label")
            # One observation per store/day for transactions and one per date for oil.
            context = rows("SELECT SUM(transactions) transactions,COUNT(transactions) observed_store_days,COUNT(*) store_days FROM (SELECT date,store_nbr,MAX(transactions) transactions FROM selected GROUP BY date,store_nbr)")[0]
            oil = rows("SELECT AVG(price) average_oil_price,COUNT(price) oil_days FROM (SELECT date,MAX(price) price FROM selected GROUP BY date)")[0]
            top_family = rows("SELECT family label,SUM(sales) value FROM selected GROUP BY family ORDER BY value DESC LIMIT 1")
            comparison = {"available": False, "sales": None, "change_pct": None, "trend": []}
            compare = p.get("compare", "none")
            if compare != "none":
                start, end = dt.date.fromisoformat(p["start"]), dt.date.fromisoformat(p["end"])
                if compare == "previous":
                    prior_end = start - dt.timedelta(days=1)
                    prior_start = prior_end - (end-start)
                else:
                    def last_year(d):
                        return d.replace(year=d.year-1, day=min(d.day, calendar.monthrange(d.year-1,d.month)[1]))
                    prior_start, prior_end = last_year(start), last_year(end)
                cp = {**p, "start": prior_start.isoformat(), "end": prior_end.isoformat()}
                cw, ca = self.where(cp)
                # Alias the source to reuse the same bucket and metric expressions.
                base = f"SELECT s.* FROM {self.source_sql()} WHERE {cw}"
                prior = rows(f"SELECT SUM(sales) sales,COUNT(*) records,MIN(date) first_date,MAX(date) last_date,COUNT(DISTINCT date) days FROM ({base})", ca)[0]
                prior_trend = rows(f"SELECT {bucket} label,{expr} value FROM ({base}) GROUP BY label ORDER BY label", ca)
                expected_days = (prior_end-prior_start).days+1
                complete = prior["first_date"] == cp["start"] and prior["last_date"] == cp["end"] and prior["days"] == summary["days"]
                comparison = {"available": prior["records"] > 0, "start": cp["start"], "end": cp["end"], "sales": prior["sales"], "days": prior["days"], "complete": complete, "expected_days": expected_days, "trend": prior_trend, "change_pct": (summary["sales"]/prior["sales"]-1)*100 if prior["sales"] else None}
            result = {"filters": p, "summary": summary, "trend": trend, "ranking": ranking, "families": families, "weekdays": weekdays, "seasonal": seasonal, "promotions": promotions, "comparison": comparison, "context": {**context, **oil}, "top_family": top_family[0] if top_family else None}
            with self.cache_lock:
                self.results_cache[cache_key] = result
                if len(self.results_cache) > 12:
                    self.results_cache.popitem(last=False)
            return {**result, "table": self.observations(p, summary["records"])}
        finally:
            conn.close()

    def observations(self, p, total):
        """Page through original rows without recalculating every chart."""
        where, args = self.where(p)
        size = int(p.get("page_size", 10))
        pages = max(1, math.ceil(total/size))
        page = min(int(p.get("page", 1)), pages)
        key = p.get("sort", "date")
        sort = ("s." if key in CSV_FIELDS[:6] else "m.") + key
        fields = ','.join('s.'+k if k in CSV_FIELDS[:6] else 'm.'+k for k in CSV_FIELDS)
        with self.connect() as conn:
            records = [dict(r) for r in conn.execute(f"SELECT {fields} FROM {self.source_sql()} WHERE {where} ORDER BY {sort} {p.get('table_direction','desc').upper()},s.id LIMIT ? OFFSET ?", [*args, size, (page-1)*size])]
        return {"rows": records, "page": page, "pages": pages, "page_size": size, "total": total}

    def export_csv(self, params):
        p = self.normalize(params)
        where, args = self.where(p)
        conn = self.connect()
        try:
            cursor = conn.execute(f"SELECT {','.join('s.'+k if k in CSV_FIELDS[:6] else 'm.'+k for k in CSV_FIELDS)} FROM {self.source_sql()} WHERE {where} ORDER BY s.date,s.id", args)
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(CSV_FIELDS)
            yield output.getvalue()
            output.seek(0); output.truncate(0)
            while True:
                batch = cursor.fetchmany(5000)
                if not batch:
                    break
                for row in batch:
                    # Neutralize formula-leading text when opened in a spreadsheet.
                    writer.writerow(["'"+v if isinstance(v,str) and v.startswith(("=", "+", "-", "@", "\t", "\r")) else v for v in row])
                yield output.getvalue()
                output.seek(0); output.truncate(0)
        finally:
            conn.close()


explorer = FavoritaExplorer()
