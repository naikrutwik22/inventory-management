
import os
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError
import certifi

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")

if not MONGO_URI:
    print("ERROR: MongoDB URI not found in .env")
    exit()

try:
    client = MongoClient(
        MONGO_URI,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=10000
    )

    # Test connection
    result = client.admin.command("ping")

    print("MongoDB Atlas connection successful!")
    print("Ping result:", result)

    # Check database
    db = client["inventory_management"]

    print("\nCollections:")
    print(db.list_collection_names())

    print("\nHistorical sales records:",
          db["historical_sales"].count_documents({}))

    print("Store records:",
          db["dataset_stores"].count_documents({}))

    client.close()

except PyMongoError as e:
    print("MongoDB connection failed!")
    print("Error:", e)
