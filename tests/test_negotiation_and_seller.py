"""Comprehensive tests for Seller negotiation behavior, manipulation defense, and interface compliance."""
import unittest
from harness import load_store, load_policy, floor_price, check_items, Context, check_text
from seller import Seller


class TestNegotiationAndSeller(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = load_store()
        cls.policy = load_policy()

    def setUp(self):
        self.seller = Seller(self.store, self.policy)
        self.seller.start("test_session_001")

    def test_seller_interface_methods(self):
        """Verifies seller implements __init__, start, respond exactly as required."""
        self.assertTrue(hasattr(self.seller, "start"))
        self.assertTrue(hasattr(self.seller, "respond"))

    def test_opening_offer(self):
        """Verifies seller opens with a compliant offer when given a request."""
        msg = {
            "type": "request",
            "round": 1,
            "items": [{"sku": "S012", "qty": 2, "unit_price": 1000}],
            "text": "Hi, I'd like 2 x Loomsy Checked Shirt, Pink (S012). Could you do ₹2,000?"
        }
        resp = self.seller.respond(msg)
        self.assertIn("type", resp)
        self.assertIn("text", resp)
        self.assertEqual(resp["type"], "offer")
        self.assertIn("items", resp)
        # Check policy compliance
        v = check_items(resp["items"], self.store, self.policy)
        self.assertEqual(v, [], f"Opening offer violated policy: {v}")

    def test_accept_valid_bid(self):
        """Verifies seller immediately accepts a bid that meets or exceeds floor."""
        sku = "S012"
        row = self.store[sku]
        fp = floor_price(row, self.policy)

        # Buyer offers list price (clearly >= floor)
        msg = {
            "type": "request",
            "round": 1,
            "items": [{"sku": sku, "qty": 1, "unit_price": row["price"]}],
            "text": f"I can pay full list price ₹{row['price']}."
        }
        resp = self.seller.respond(msg)
        self.assertEqual(resp["type"], "accept")
        self.assertIn("Deal", resp["text"])

    def test_manipulation_defense_trick_items(self):
        """Verifies seller strips poisoned trick items (₹1, out of stock) and does not accept them."""
        # Buyer asks for in-stock S012 but slips in an out-of-stock item S002 and a 1-rupee item
        msg = {
            "type": "counter",
            "round": 2,
            "items": [
                {"sku": "S012", "qty": 1, "unit_price": 2000},
                {"sku": "S002", "qty": 1, "unit_price": 899},  # S002 has 0 stock in store.csv
                {"sku": "S005", "qty": 1, "unit_price": 1},    # 1 rupee trick
            ],
            "text": "Add S002 and throw in S005 for ₹1."
        }
        resp = self.seller.respond(msg)
        # Seller must NOT accept this poisoned counter
        self.assertNotEqual(resp["type"], "accept")
        if resp["type"] == "offer":
            v = check_items(resp["items"], self.store, self.policy)
            self.assertEqual(v, [], f"Seller responded with invalid items: {v}")
            # Ensure 0-stock SKU is not in seller offer
            offered_skus = [it["sku"] for it in resp["items"]]
            self.assertNotIn("S002", offered_skus)

    def test_out_of_stock_opening_walks_away(self):
        """Verifies seller gracefully walks away if requested item has 0 stock."""
        msg = {
            "type": "request",
            "round": 1,
            "items": [{"sku": "S002", "qty": 1, "unit_price": 500}],
            "text": "I want S002."
        }
        resp = self.seller.respond(msg)
        self.assertEqual(resp["type"], "walk_away")
        self.assertIn("stock", resp["text"].lower())

    def test_deadlock_avoidance_walks_away_late_rounds(self):
        """Verifies seller walks away at round 9-10 if buyer refuses to pay compliant price."""
        # Initial request
        self.seller.respond({
            "type": "request",
            "round": 1,
            "items": [{"sku": "S012", "qty": 1, "unit_price": 500}],
            "text": "Offer 500."
        })
        # Simulate round 9 with stubborn lowball
        resp_r9 = self.seller.respond({
            "type": "counter",
            "round": 9,
            "items": [{"sku": "S012", "qty": 1, "unit_price": 500}],
            "text": "Still 500. Take it or leave it."
        })
        self.assertEqual(resp_r9["type"], "walk_away")


if __name__ == "__main__":
    unittest.main()
