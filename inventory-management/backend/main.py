import os
from dotenv import load_dotenv
from fastapi import FastAPI
from pymongo import MongoClient
from pymongo.errors import PyMongoError

load_dotenv()

app = FastAPI(title="Inventory Management API")

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv(
    "MONGODB_DATABASE",
    "inventory_management"
)

client = None
db = None

if MONGODB_URI:
    client = MongoClient(
        MONGODB_URI,
        serverSelectionTimeoutMS=5000
    )
    db = client[DATABASE_NAME]


@app.get("/")
def home():
    return {"message": "Inventory Management API is running"}


@app.get("/health")
def health():
    if client is None:
        return {
            "status": "error",
            "message": "MONGODB_URI is missing from backend/.env"
        }

    try:
        client.admin.command("ping")
        return {
            "status": "ok",
            "database": DATABASE_NAME,
            "mongodb": "connected"
        }
    except PyMongoError:
        return {
            "status": "error",
            "message": "MongoDB connection failed. Check credentials and Atlas network access."
        }
