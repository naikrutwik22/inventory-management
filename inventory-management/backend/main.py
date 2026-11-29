from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
import os
import datetime
import random
import re

# ==============================
# ENVIRONMENT VARIABLES
# ==============================

env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(env_path)
load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "inventory_management")

# Resolve Atlas lazily so a DNS/configuration failure cannot stop the HTTP app.
from database import LazyDatabase
db = LazyDatabase(MONGODB_URI, MONGODB_DATABASE)

# Core Collections
products_collection = db["products"]
sales_collection = db["sales"]
historical_sales_collection = db["historical_sales"]
stores_collection = db["dataset_stores"]
activities_collection = db["activities"]

# Favorita Analytics Engine
from favorita_analytics import FavoritaAnalyticsEngine
favorita_engine = FavoritaAnalyticsEngine(db)

# ==============================
# FASTAPI APPLICATION
# ==============================

app = FastAPI(
    title="VyaparAI Kirana Inventory & Logistics API",
    description="Full-featured Backend API for Kirana Stores & MSMEs with MongoDB Integration, POS, Analytics, and Demand Forecasting",
    version="2.0.0"
)

# Historical analytics loads lazily: operational inventory does not depend on it.

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from analytics_routes import router as analytics_router
app.include_router(analytics_router)
from retail_analytics_routes import create_retail_router
app.include_router(create_retail_router(db))
from favorita_history_routes import create_history_router
app.include_router(create_history_router(db))
from demand_routes import create_demand_router
app.include_router(create_demand_router(db=db))

# ==============================
# PYDANTIC MODELS
# ==============================

class ProductCreate(BaseModel):
    name: str
    sku: str
    category: str
    quantity: int = Field(ge=0)
    unit_price: float = Field(ge=0)
    low_stock_threshold: int = Field(default=10, ge=0)
    supplier: Optional[str] = None
    pack_size: Optional[str] = None
    barcode: Optional[str] = None
    cost_price: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    emoji: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    sku: Optional[str] = None
    category: Optional[str] = None
    quantity: Optional[int] = Field(default=None, ge=0)
    unit_price: Optional[float] = Field(default=None, ge=0)
    low_stock_threshold: Optional[int] = Field(default=None, ge=0)
    supplier: Optional[str] = None
    pack_size: Optional[str] = None
    barcode: Optional[str] = None
    cost_price: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    emoji: Optional[str] = None


class SaleItemInput(BaseModel):
    product_id: Optional[str] = None
    productId: Optional[str] = None
    sku: Optional[str] = None
    name: str
    qty: int = Field(gt=0)
    price: float = Field(ge=0)
    unit: Optional[str] = "Unit"


class SaleCreateInput(BaseModel):
    id: Optional[str] = None
    customer: Optional[str] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    items: List[SaleItemInput]
    payment_mode: Optional[str] = None
    paymentMode: Optional[str] = None
    discount: Optional[float] = 0.0
    total: Optional[float] = None


# ==============================
# HELPER FUNCTIONS
# ==============================

def serialize_doc(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not doc:
        return None
    d = dict(doc)
    if "_id" in d:
        d["_id"] = str(d["_id"])
    for k, v in d.items():
        if isinstance(v, (datetime.datetime, datetime.date)):
            d[k] = v.isoformat()
    return d


def serialize_product(product: Dict[str, Any]) -> Dict[str, Any]:
    return serialize_doc(product)


def validate_product_id(product_id: str) -> ObjectId:
    if not ObjectId.is_valid(product_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid product ID"
        )
    return ObjectId(product_id)


def log_activity(activity_type: str, title: str, description: str):
    try:
        activities_collection.insert_one({
            "type": activity_type,
            "title": title,
            "description": description,
            "timestamp": datetime.datetime.utcnow()
        })
    except Exception:
        pass


# ==============================
# HOME & HEALTH CHECK
# ==============================

@app.get("/")
def home():
    from fastapi.responses import FileResponse
    from pathlib import Path
    return FileResponse(Path(__file__).resolve().parent.parent / "frontend" / "index.html")


@app.get("/health")
def health_check():
    try:
        db.command("ping")
        prod_count = products_collection.count_documents({})
        hist_count = historical_sales_collection.count_documents({})
        return {
            "status": "healthy",
            "database": "connected",
            "collections": {
                "products": prod_count,
                "historical_sales": hist_count,
                "sales": sales_collection.count_documents({})
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail="MongoDB connection is unavailable. Check server configuration, DNS/network access and Atlas access rules."
        )


# ==============================
# DASHBOARD SUMMARY
# ==============================

@app.get("/dashboard/summary")
def get_dashboard_summary():
    try:
        total_products = products_collection.count_documents({})

        pipeline = [
            {
                "$group": {
                    "_id": None,
                    "total_units": {"$sum": "$quantity"},
                    "inventory_valuation": {"$sum": {"$multiply": ["$quantity", "$unit_price"]}},
                    "estimated_cost": {
                        "$sum": {
                            "$multiply": [
                                "$quantity",
                                {"$ifNull": ["$cost_price", "$unit_price"]}
                            ]
                        }
                    }
                }
            }
        ]
        agg = list(products_collection.aggregate(pipeline))
        total_units = agg[0]["total_units"] if agg else 0
        inventory_valuation = round(agg[0]["inventory_valuation"], 2) if agg else 0.0
        estimated_cost = round(agg[0]["estimated_cost"], 2) if agg else 0.0
        potential_margin = round(((inventory_valuation - estimated_cost) / inventory_valuation) * 100, 1) if inventory_valuation > 0 else 0.0

        low_stock_count = products_collection.count_documents({
            "$expr": {
                "$and": [
                    {"$lte": ["$quantity", "$low_stock_threshold"]},
                    {"$gt": ["$quantity", 0]}
                ]
            }
        })
        out_of_stock_count = products_collection.count_documents({"quantity": 0})

        # Category breakdown
        cat_pipeline = [
            {
                "$group": {
                    "_id": "$category",
                    "count": {"$sum": 1},
                    "value": {"$sum": {"$multiply": ["$quantity", "$unit_price"]}},
                    "units": {"$sum": "$quantity"}
                }
            },
            {"$sort": {"value": -1}}
        ]
        cat_breakdown = [
            {
                "category": c["_id"],
                "count": c["count"],
                "value": round(c["value"], 2),
                "units": c["units"]
            }
            for c in products_collection.aggregate(cat_pipeline)
        ]

        total_sales_count = sales_collection.count_documents({})
        sales_agg = list(sales_collection.aggregate([
            {"$group": {"_id": None, "total_revenue": {"$sum": "$total"}}}
        ]))
        total_sales_revenue = round(sales_agg[0]["total_revenue"], 2) if sales_agg else 0.0

        recent_sales = [serialize_doc(s) for s in sales_collection.find().sort("created_at", -1).limit(5)]
        recent_activities = [serialize_doc(a) for a in activities_collection.find().sort("timestamp", -1).limit(6)]

        return {
            "total_products": total_products,
            "total_units": total_units,
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
            "inventory_valuation": inventory_valuation,
            "estimated_cost": estimated_cost,
            "potential_margin_pct": potential_margin,
            "category_breakdown": cat_breakdown,
            "total_sales_count": total_sales_count,
            "total_sales_revenue": total_sales_revenue,
            "recent_sales": recent_sales,
            "recent_activities": recent_activities
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch dashboard summary: {str(e)}")


# ==============================
# LOW STOCK PRODUCTS
# IMPORTANT: Must be declared BEFORE /products/{product_id}
# ==============================

@app.get("/products/low-stock")
def get_low_stock_products():
    products = list(
        products_collection.find({
            "$expr": {
                "$lte": [
                    "$quantity",
                    "$low_stock_threshold"
                ]
            }
        }).sort("quantity", 1)
    )

    return [serialize_doc(p) for p in products]


# ==============================
# GET ALL PRODUCTS (WITH OPTIONAL FILTER)
# ==============================

@app.get("/products")
def get_all_products(
    category: Optional[str] = None,
    search: Optional[str] = None
):
    query: Dict[str, Any] = {}

    if isinstance(category, str) and category and category != "ALL":
        if category in ["Snacks & Beverages", "Snacks & Tea"]:
            query["category"] = {"$in": ["Snacks & Beverages", "Snacks & Tea"]}
        elif category in ["Personal & Home Care", "Home & Personal Care"]:
            query["category"] = {"$in": ["Personal & Home Care", "Home & Personal Care"]}
        else:
            query["category"] = category

    if isinstance(search, str) and search.strip():
        pattern = {"$regex": re.escape(search.strip()), "$options": "i"}
        query["$or"] = [
            {"name": pattern},
            {"sku": pattern},
            {"barcode": pattern},
            {"supplier": pattern}
        ]

    products = list(products_collection.find(query).sort("name", 1))

    return [serialize_doc(p) for p in products]


# ==============================
# CREATE PRODUCT
# ==============================

@app.post("/products", status_code=201)
def create_product(product: ProductCreate):
    existing_product = products_collection.find_one({"sku": product.sku})

    if existing_product:
        raise HTTPException(
            status_code=400,
            detail="Product with this SKU already exists"
        )

    product_data = product.dict()
    now = datetime.datetime.utcnow()
    product_data["created_at"] = now
    product_data["updated_at"] = now

    result = products_collection.insert_one(product_data)
    created_product = products_collection.find_one({"_id": result.inserted_id})

    log_activity(
        "product_created",
        f"Product Added: {product.name}",
        f"Added {product.name} ({product.sku}) with stock {product.quantity} {product.unit or 'Unit'}."
    )

    return serialize_doc(created_product)


# ==============================
# GET PRODUCT BY ID
# ==============================

@app.get("/products/{product_id}")
def get_product_by_id(product_id: str):
    object_id = validate_product_id(product_id)
    product = products_collection.find_one({"_id": object_id})

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return serialize_doc(product)


# ==============================
# UPDATE PRODUCT
# ==============================

@app.put("/products/{product_id}")
def update_product(
    product_id: str,
    product_update: ProductUpdate
):
    object_id = validate_product_id(product_id)
    existing_product = products_collection.find_one({"_id": object_id})

    if not existing_product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    update_data = product_update.dict(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    if "sku" in update_data:
        duplicate_sku = products_collection.find_one({
            "sku": update_data["sku"],
            "_id": {"$ne": object_id}
        })

        if duplicate_sku:
            raise HTTPException(
                status_code=400,
                detail="Another product already uses this SKU"
            )

    update_data["updated_at"] = datetime.datetime.utcnow()

    products_collection.update_one(
        {"_id": object_id},
        {"$set": update_data}
    )

    updated_product = products_collection.find_one({"_id": object_id})

    # Activity log for stock or price adjustments
    if "quantity" in update_data:
        old_q = existing_product.get("quantity", 0)
        new_q = update_data["quantity"]
        diff = new_q - old_q
        sign = "+" if diff > 0 else ""
        log_activity(
            "stock_update",
            f"Stock Adjusted: {existing_product.get('name')}",
            f"Stock changed from {old_q} to {new_q} ({sign}{diff})."
        )
    else:
        log_activity(
            "product_updated",
            f"Product Updated: {existing_product.get('name')}",
            f"Updated details for {existing_product.get('name')} ({existing_product.get('sku')})."
        )

    return serialize_doc(updated_product)


# ==============================
# DELETE PRODUCT
# ==============================

@app.delete("/products/{product_id}")
def delete_product(product_id: str):
    object_id = validate_product_id(product_id)
    product = products_collection.find_one({"_id": object_id})

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    products_collection.delete_one({"_id": object_id})

    log_activity(
        "product_deleted",
        f"Product Deleted: {product.get('name')}",
        f"Deleted {product.get('name')} ({product.get('sku')}) from catalog."
    )

    return {
        "message": "Product deleted successfully",
        "product_id": product_id
    }


# ==============================
# SALES & POINT OF SALE (POS)
# ==============================

@app.post("/sales", status_code=201)
def create_sale(sale: SaleCreateInput):
    if not sale.items:
        raise HTTPException(status_code=400, detail="Cannot record an empty sale")

    customer_name = sale.customer or sale.customer_name or "Walk-in Customer"
    payment_mode = sale.payment_mode or sale.paymentMode or "UPI"
    discount = float(sale.discount or 0.0)

    # 1. Verification phase: Check existence and stock for all items
    verified_items = []
    for item in sale.items:
        product = None
        pid = item.product_id or item.productId

        if pid and ObjectId.is_valid(pid):
            product = products_collection.find_one({"_id": ObjectId(pid)})

        if not product and item.sku:
            product = products_collection.find_one({"sku": item.sku})

        if not product:
            product = products_collection.find_one({"name": item.name})

        if not product:
            raise HTTPException(
                status_code=400,
                detail=f"Product '{item.name}' not found in inventory."
            )

        current_stock = product.get("quantity", 0)
        if current_stock < item.qty:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for '{product.get('name')}'. Available: {current_stock}, Requested: {item.qty}."
            )

        verified_items.append((item, product))

    # 2. Execution phase: Atomically decrement stock in MongoDB
    sale_items_data = []
    subtotal = 0.0

    for item, product in verified_items:
        products_collection.update_one(
            {"_id": product["_id"]},
            {"$inc": {"quantity": -item.qty}, "$set": {"updated_at": datetime.datetime.utcnow()}}
        )

        item_subtotal = round(item.qty * item.price, 2)
        subtotal += item_subtotal

        sale_items_data.append({
            "product_id": str(product["_id"]),
            "sku": product.get("sku", ""),
            "name": product.get("name", item.name),
            "qty": item.qty,
            "unit": item.unit or product.get("unit", "Unit"),
            "price": item.price,
            "subtotal": item_subtotal
        })

    final_total = max(0.0, round(subtotal - discount, 2))
    invoice_id = sale.id or f"INV-{datetime.datetime.utcnow().year}-{random.randint(1000, 9999)}"

    sale_doc = {
        "invoice_id": invoice_id,
        "customer": customer_name,
        "customer_phone": sale.customer_phone or "",
        "items": sale_items_data,
        "subtotal": round(subtotal, 2),
        "discount": round(discount, 2),
        "total": final_total,
        "payment_mode": payment_mode,
        "created_at": datetime.datetime.utcnow()
    }

    result = sales_collection.insert_one(sale_doc)
    created_sale = sales_collection.find_one({"_id": result.inserted_id})

    log_activity(
        "sale_completed",
        f"Sale Completed: {invoice_id}",
        f"Invoice {invoice_id} billed for ₹{final_total:,.2f} via {payment_mode} to {customer_name} ({len(sale_items_data)} items)."
    )

    return serialize_doc(created_sale)


@app.get("/sales")
def get_all_sales(limit: int = 50):
    sales = list(sales_collection.find().sort("created_at", -1).limit(limit))
    return [serialize_doc(s) for s in sales]


@app.get("/sales/{sale_id}")
def get_sale_by_id(sale_id: str):
    sale = None
    if ObjectId.is_valid(sale_id):
        sale = sales_collection.find_one({"_id": ObjectId(sale_id)})
    if not sale:
        sale = sales_collection.find_one({"invoice_id": sale_id})

    if not sale:
        raise HTTPException(status_code=404, detail="Sale invoice not found")

    return serialize_doc(sale)


# ==============================
# ANALYTICS & HISTORICAL DATA
# ==============================

@app.get("/analytics/summary")
def get_analytics_summary(period: Optional[str] = "month"):
    favorita_engine.load()
    sales = list(sales_collection.find())
    products = list(products_collection.find())
    period_data = favorita_engine.get_period_analytics(period, sales, products)
    period_data["grand_summary"] = favorita_engine.grand_summary
    period_data["data_distinction"] = {
        "favorita_historical": "99,792 macro store-level monthly records (2013-2017) used for seasonal demand and category trends.",
        "products_catalog": "135 operational Kirana SKU documents with active stock counts, barcodes, and reorder levels.",
        "sales_transactions": "Completed POS checkout receipts with itemized pricing, payments, and atomic stock deduction."
    }
    return period_data


@app.get("/analytics/historical-sales")
def get_historical_monthly_sales():
    favorita_engine.load()
    return favorita_engine.monthly_series


@app.get("/analytics/category-trends")
def get_historical_category_trends(limit: int = 15):
    favorita_engine.load()
    return favorita_engine.family_sales[:limit]


@app.get("/analytics/store-performance")
def get_historical_store_performance(limit: int = 10):
    favorita_engine.load()
    return favorita_engine.store_performance[:limit]


@app.get("/analytics/promotion-analysis")
def get_historical_promotion_analysis():
    favorita_engine.load()
    return favorita_engine.promotion_analysis


@app.get("/analytics/yearly-growth")
def get_historical_yearly_growth():
    favorita_engine.load()
    return favorita_engine.yearly_series


# ==============================
# AI DEMAND FORECASTING
# ==============================

@app.get("/forecast/category-demand")
def get_category_demand_forecast():
    raise HTTPException(410, "This legacy static endpoint has been replaced by POST /forecast/run. Choose genuine Favorita history or sufficient operational POS; fixed category growth values are not provided.")


# ==============================
# SMART LOW STOCK & RESTOCKING
# ==============================

@app.get("/restock/recommendations")
def get_restock_recommendations():
    low_stock_prods = list(products_collection.find({
        "$expr": {"$lte": ["$quantity", "$low_stock_threshold"]}
    }).sort("quantity", 1))

    recommendations = []
    total_est_cost = 0.0

    for p in low_stock_prods:
        qty = p.get("quantity", 0)
        reorder_level = p.get("low_stock_threshold", 10)
        cost_price = p.get("cost_price", p.get("unit_price", 0) * 0.8)
        suggested_order = max(10, (reorder_level * 2) - qty)
        est_cost = round(suggested_order * cost_price, 2)
        total_est_cost += est_cost

        priority = "CRITICAL" if qty == 0 else "HIGH" if qty <= (reorder_level // 2) else "MEDIUM"

        recommendations.append({
            "product_id": str(p["_id"]),
            "name": p.get("name", ""),
            "sku": p.get("sku", ""),
            "category": p.get("category", ""),
            "current_stock": qty,
            "unit": p.get("unit", "Unit"),
            "reorder_threshold": reorder_level,
            "suggested_order_qty": suggested_order,
            "cost_price": cost_price,
            "estimated_order_cost": est_cost,
            "supplier": p.get("supplier", "Local Wholesaler"),
            "priority": priority
        })

    return {
        "items_needing_restock": len(recommendations),
        "total_estimated_restock_cost": round(total_est_cost, 2),
        "recommendations": recommendations
    }


# ==============================
# SUPPLIER / WHOLESALER NETWORK
# ==============================

@app.get("/suppliers")
def get_suppliers():
    pipeline = [
        {
            "$group": {
                "_id": "$supplier",
                "product_count": {"$sum": 1},
                "total_units": {"$sum": "$quantity"},
                "total_value": {"$sum": {"$multiply": ["$quantity", "$unit_price"]}},
                "categories": {"$addToSet": "$category"}
            }
        },
        {"$sort": {"product_count": -1}}
    ]

    suppliers = []
    for s in products_collection.aggregate(pipeline):
        name = s["_id"] or "Unassigned Supplier"
        suppliers.append({
            "name": name,
            "product_count": s["count"] if "count" in s else s["product_count"],
            "total_units": s["total_units"],
            "total_value": round(s["total_value"], 2),
            "categories": s.get("categories", []),
            "status": "Verified FMCG Partner"
        })

    return suppliers


@app.get("/suppliers/{supplier_name}/products")
def get_supplier_products(supplier_name: str):
    products = list(products_collection.find({"supplier": supplier_name}))
    return [serialize_doc(p) for p in products]


# ==============================
# AI COPILOT QUERY
# ==============================

from copilot import create_copilot_router
app.include_router(create_copilot_router(db=db))


# ==============================
# RECENT ACTIVITIES
# ==============================

@app.get("/activities")
def get_recent_activities(limit: int = 15):
    acts = list(activities_collection.find().sort("timestamp", -1).limit(limit))
    return [serialize_doc(a) for a in acts]


from fastapi.responses import Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pymongo.errors import PyMongoError

@app.exception_handler(PyMongoError)
async def database_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail":"MongoDB is unavailable. Check server configuration, DNS/network access and Atlas access rules."})

@app.get("/app-config.js", include_in_schema=False)
def app_config():
    return Response('window.VYAPAR_CONFIG={mode:"operational",apiBase:location.origin};',media_type="application/javascript",headers={"Cache-Control":"no-store"})

app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend", html=True), name="frontend")
