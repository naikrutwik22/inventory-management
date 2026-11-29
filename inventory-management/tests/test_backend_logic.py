"""
Unit tests for Inventory Management System Backend Models and Logic.
Can run offline without requiring an active database or network connection.
"""

import unittest
from bson import ObjectId
import datetime

# Import models from main.py
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from main import (
    ProductCreate,
    ProductUpdate,
    SaleItemInput,
    SaleCreateInput,
    serialize_doc,
    validate_product_id,
    app
)

class TestInventoryBackend(unittest.TestCase):

    def test_product_create_validation(self):
        # Valid product
        prod = ProductCreate(
            name="Aashirvaad Atta",
            sku="SKU-ATT-001",
            category="Staples & Grains",
            quantity=42,
            unit_price=248.0,
            low_stock_threshold=15,
            supplier="Metro Cash & Carry",
            cost_price=215.0,
            pack_size="5 kg",
            unit="Bag"
        )
        self.assertEqual(prod.name, "Aashirvaad Atta")
        self.assertEqual(prod.quantity, 42)
        self.assertEqual(prod.cost_price, 215.0)

    def test_product_update_partial(self):
        # Partial update with only quantity
        update = ProductUpdate(quantity=50)
        data = update.dict(exclude_unset=True)
        self.assertEqual(data, {"quantity": 50})
        self.assertNotIn("name", data)

    def test_sale_create_validation(self):
        sale = SaleCreateInput(
            customer="Ramesh Patel",
            payment_mode="UPI",
            items=[
                SaleItemInput(productId="507f1f77bcf86cd799439011", name="Tata Salt", qty=2, price=28.0),
                SaleItemInput(productId="507f1f77bcf86cd799439012", name="Maggi Noodles", qty=4, price=14.0)
            ]
        )
        self.assertEqual(len(sale.items), 2)
        self.assertEqual(sale.payment_mode, "UPI")
        self.assertEqual(sale.customer, "Ramesh Patel")

    def test_serialize_doc(self):
        doc = {
            "_id": ObjectId("507f1f77bcf86cd799439011"),
            "name": "Tata Salt",
            "created_at": datetime.datetime(2026, 11, 18, 10, 0, 0)
        }
        serialized = serialize_doc(doc)
        self.assertEqual(serialized["_id"], "507f1f77bcf86cd799439011")
        self.assertEqual(serialized["created_at"], "2026-11-18T10:00:00")

    def test_validate_product_id(self):
        valid_id = "507f1f77bcf86cd799439011"
        oid = validate_product_id(valid_id)
        self.assertIsInstance(oid, ObjectId)

        with self.assertRaises(Exception):
            validate_product_id("invalid-id-123")

    def test_cors_origins(self):
        # Check CORS middleware configuration
        cors_middlewares = [m for m in app.user_middleware if "CORSMiddleware" in str(m.cls)]
        self.assertTrue(len(cors_middlewares) > 0)

if __name__ == "__main__":
    unittest.main()

