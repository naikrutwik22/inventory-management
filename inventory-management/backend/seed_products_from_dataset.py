"""
seed_products_from_dataset.py
─────────────────────────────────────────────────────────────────────────────
PURPOSE
    The Favorita (store-sales-time-series-forecasting) Kaggle dataset contains
    historical SALES AGGREGATIONS grouped by store × product-family × month.

    It does NOT contain:
      • Individual product names or SKUs
      • Unit prices or cost prices
      • Physical stock quantities or reorder levels
      • Barcodes or pack sizes

    Therefore we cannot import real inventory quantities from this dataset.

WHAT THIS SCRIPT DOES
    1. Reads the 33 unique product-family categories from the already-imported
       historical_sales collection (avoids re-reading the 121 MB train.csv).
    2. Creates ONE placeholder product document per family in the `products`
       collection with:
         - A stable, deterministic SKU (e.g. FAV-BEVERAGES-001)
         - quantity = 0  (must be filled in by the store owner)
         - unit_price = 0.0  (must be filled in)
         - A note that this is a placeholder derived from the Favorita dataset
    3. SKIPS any family whose SKU already exists (fully idempotent — safe to
       re-run).
    4. Never touches the existing Parle-G or Pringles documents.

USAGE
    python seed_products_from_dataset.py
"""

import os
import re
from dotenv import load_dotenv
from pymongo import MongoClient

# ──────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
if not MONGO_URI:
    raise ValueError("MongoDB URI is missing from .env")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
db = client["inventory_management"]

products_collection = db["products"]
historical_sales_collection = db["historical_sales"]

# ──────────────────────────────────────────────
# Step 1: Read unique families from historical_sales
# (already imported — no need to re-read the CSV)
# ──────────────────────────────────────────────

families = sorted(historical_sales_collection.distinct("family"))

print(f"Found {len(families)} product families in historical_sales:")
for f in families:
    print(f"  {f}")

# ──────────────────────────────────────────────
# Step 2: Map Favorita families to kirana-friendly categories
# ──────────────────────────────────────────────

FAMILY_TO_CATEGORY = {
    "AUTOMOTIVE":               "Hardware & Accessories",
    "BABY CARE":                "Personal & Home Care",
    "BEAUTY":                   "Personal & Home Care",
    "BEVERAGES":                "Snacks & Beverages",
    "BOOKS":                    "Stationery & Office",
    "BREAD/BAKERY":             "Dairy & Bakery",
    "CELEBRATION":              "Snacks & Beverages",
    "CLEANING":                 "Personal & Home Care",
    "DAIRY":                    "Dairy & Bakery",
    "DELI":                     "Staples & Grains",
    "EGGS":                     "Dairy & Bakery",
    "FROZEN FOODS":             "Dairy & Bakery",
    "GROCERY I":                "Staples & Grains",
    "GROCERY II":               "Staples & Grains",
    "HARDWARE":                 "Hardware & Accessories",
    "HOME AND KITCHEN I":       "Personal & Home Care",
    "HOME AND KITCHEN II":      "Personal & Home Care",
    "HOME APPLIANCES":          "Hardware & Accessories",
    "HOME CARE":                "Personal & Home Care",
    "LADIESWEAR":               "Clothing & Accessories",
    "LAWN AND GARDEN":          "Hardware & Accessories",
    "LINGERIE":                 "Clothing & Accessories",
    "LIQUOR,WINE,BEER":         "Snacks & Beverages",
    "MAGAZINES":                "Stationery & Office",
    "MEATS":                    "Staples & Grains",
    "PERSONAL CARE":            "Personal & Home Care",
    "PET SUPPLIES":             "Personal & Home Care",
    "PLAYERS AND ELECTRONICS":  "Hardware & Accessories",
    "POULTRY":                  "Staples & Grains",
    "PREPARED FOODS":           "Staples & Grains",
    "PRODUCE":                  "Staples & Grains",
    "SCHOOL AND OFFICE SUPPLIES": "Stationery & Office",
    "SEAFOOD":                  "Staples & Grains",
}

CATEGORY_EMOJI = {
    "Staples & Grains":       "🌾",
    "Dairy & Bakery":         "🧈",
    "Snacks & Beverages":     "🍪",
    "Personal & Home Care":   "🧼",
    "Hardware & Accessories": "🔧",
    "Stationery & Office":    "📚",
    "Clothing & Accessories": "👗",
    "Spices & Masalas":       "🌶️",
    "Edible Oils":            "🌻",
}

def family_to_sku(family: str) -> str:
    """Convert a Favorita family name to a stable, uppercase alphanumeric SKU."""
    slug = re.sub(r"[^A-Z0-9]", "-", family.upper()).strip("-")
    slug = re.sub(r"-+", "-", slug)
    return f"FAV-{slug}-001"

def family_to_name(family: str) -> str:
    """Convert family name to a readable product name."""
    return family.title().replace("And", "and").replace("Or", "or")

# ──────────────────────────────────────────────
# Step 3: Collect all existing SKUs to avoid duplicates
# ──────────────────────────────────────────────

existing_skus = set(
    doc["sku"] for doc in products_collection.find({}, {"sku": 1, "_id": 0})
)
print(f"\nExisting SKUs in products collection ({len(existing_skus)} total):")
for sku in sorted(existing_skus):
    print(f"  {sku}")

# ──────────────────────────────────────────────
# Step 4: Build placeholder products and insert new ones only
# ──────────────────────────────────────────────

inserted = 0
skipped = 0
placeholder_docs = []

for family in families:
    sku = family_to_sku(family)
    if sku in existing_skus:
        print(f"  SKIP (SKU exists): {sku}")
        skipped += 1
        continue

    category = FAMILY_TO_CATEGORY.get(family, "Staples & Grains")
    emoji = CATEGORY_EMOJI.get(category, "📦")
    name = f"{family_to_name(family)} (Placeholder)"

    doc = {
        "name": name,
        "sku": sku,
        "category": category,
        "quantity": 0,          # ⚠️ Placeholder — real stock must be entered
        "unit_price": 0.0,      # ⚠️ Placeholder — real price must be entered
        "low_stock_threshold": 10,
        "supplier": "",
        "pack_size": "",
        "barcode": "",
        "cost_price": 0.0,
        "unit": "Unit",
        "emoji": emoji,
        # Metadata so users know this came from the Favorita dataset
        "source": "Favorita Dataset — placeholder; populate quantity and price",
        "favorita_family": family,
    }
    placeholder_docs.append(doc)

if placeholder_docs:
    result = products_collection.insert_many(placeholder_docs)
    inserted = len(result.inserted_ids)
    print(f"\n✅ Inserted {inserted} new placeholder products.")
else:
    print("\n✅ No new products to insert (all families already have SKUs).")

print(f"   Skipped (already exist): {skipped}")

# ──────────────────────────────────────────────
# Step 5: Verify final state
# ──────────────────────────────────────────────

total = products_collection.count_documents({})
print(f"\n=== FINAL STATE ===")
print(f"Total products in collection: {total}")
print(f"\nAll products (name | sku | quantity | unit_price):")
for doc in products_collection.find({}, {"name": 1, "sku": 1, "quantity": 1, "unit_price": 1, "_id": 0}):
    print(f"  {doc.get('name', '?'):50s}  {doc.get('sku', '?'):35s}  qty={doc.get('quantity', '?')}  price={doc.get('unit_price', '?')}")

client.close()
print("\nDone.")
