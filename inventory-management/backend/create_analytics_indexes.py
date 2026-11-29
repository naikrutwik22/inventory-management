"""Add one useful month-first historical index; never edits source documents.

The existing (store_nbr, family, month) index serves store/family queries.
This complementary index serves year and custom-month range filters.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
import certifi

if __name__=='__main__':
    load_dotenv(Path(__file__).parent/'.env')
    uri=os.getenv('MONGODB_URI') or os.getenv('MONGO_URI')
    if not uri:raise SystemExit('MongoDB URI is not configured.')
    client=MongoClient(uri,tlsCAFile=certifi.where(),serverSelectionTimeoutMS=12000)
    db=client[os.getenv('MONGODB_DATABASE','inventory_management')]
    result=db.historical_sales.create_index([('month',1),('store_nbr',1),('family',1)],name='analytics_month_store_family')
    print('Historical date-filter index ready:',result)
    client.close()
