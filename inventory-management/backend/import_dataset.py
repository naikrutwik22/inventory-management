
import os
import pandas as pd

from dotenv import load_dotenv
from pymongo import MongoClient

# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    raise ValueError("MONGO_URI is missing from .env")

DATA_DIR = "data/store-sales-time-series-forecasting"

TRAIN_FILE = os.path.join(DATA_DIR, "train.csv")
STORES_FILE = os.path.join(DATA_DIR, "stores.csv")

# ==========================================
# 2. CONNECT TO MONGODB
# ==========================================

client = MongoClient(MONGO_URI)

db = client["inventory_management"]

historical_sales_collection = db["historical_sales"]
stores_collection = db["dataset_stores"]

print("Connected to MongoDB Atlas!")

# ==========================================
# 3. PROCESS HISTORICAL SALES DATA
# ==========================================

print("Processing historical sales dataset...")

chunk_size = 100000

aggregated_chunks = []

for chunk in pd.read_csv(TRAIN_FILE, chunksize=chunk_size):

    # Convert date into datetime format
    chunk["date"] = pd.to_datetime(chunk["date"])

    # Extract month
    chunk["month"] = chunk["date"].dt.strftime("%Y-%m")

    # Aggregate sales by store, category and month
    grouped = (
        chunk.groupby(
            ["store_nbr", "family", "month"],
            as_index=False
        )
        .agg(
            total_sales=("sales", "sum"),
            total_onpromotion=("onpromotion", "sum")
        )
    )

    aggregated_chunks.append(grouped)

    print("Processed a chunk...")

# Combine aggregated chunks
final_data = pd.concat(
    aggregated_chunks,
    ignore_index=True
)

# Aggregate again because the same store/category/month
# may occur in multiple chunks
final_data = (
    final_data.groupby(
        ["store_nbr", "family", "month"],
        as_index=False
    )
    .agg(
        total_sales=("total_sales", "sum"),
        total_onpromotion=("total_onpromotion", "sum")
    )
)

print("Total aggregated records:", len(final_data))

# ==========================================
# 4. IMPORT HISTORICAL SALES INTO MONGODB
# ==========================================

print("Importing historical sales into MongoDB...")

# This collection is dedicated to the public dataset.
# Re-running this script replaces its previous contents.
historical_sales_collection.delete_many({})

records = final_data.to_dict("records")

batch_size = 1000

for i in range(0, len(records), batch_size):

    batch = records[i:i + batch_size]

    historical_sales_collection.insert_many(batch)

    print(f"Inserted {min(i + batch_size, len(records))} records")

# Create an index for faster queries
historical_sales_collection.create_index(
    [("store_nbr", 1), ("family", 1), ("month", 1)]
)

print("Historical sales imported successfully!")

# ==========================================
# 5. IMPORT STORE DETAILS
# ==========================================

print("Importing store details...")

stores_df = pd.read_csv(STORES_FILE)

stores_records = stores_df.to_dict("records")

stores_collection.delete_many({})

if stores_records:
    stores_collection.insert_many(stores_records)

print("Store details imported successfully!")

# ==========================================
# 6. VERIFY DATABASE
# ==========================================

print("\n========== DATABASE VERIFICATION ==========")

print(
    "Historical sales records:",
    historical_sales_collection.count_documents({})
)

print(
    "Store records:",
    stores_collection.count_documents({})
)

print("\nSample historical sales record:")

print(
    historical_sales_collection.find_one(
        {},
        {"_id": 0}
    )
)

print("\nDAY 1 DATA IMPORT COMPLETED!")

client.close()
