"""Comprehensive tests for financial calculations, catalog, inventory, and policy validation."""
import unittest
from harness import load_store, load_policy, floor_price
from data.catalog_service import CatalogService
from tools.financial_tools import (
    calculate_floor,
    calculate_basket_metrics,
    compute_concession_price,
    is_price_compliant,
)
from tools.policy_validator import (
    check_items,
    check_text,
    ValidationContext,
    validate_offer_complete,
)
from tools.bundle_optimizer import BundleOptimizer


class TestToolsAndPolicies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = load_store()
        cls.policy = load_policy()
        cls.catalog = CatalogService(cls.store, cls.policy)

    def test_floor_price_exact_match(self):
        """Verifies calculate_floor matches official harness.floor_price for every SKU."""
        for sku, row in self.store.items():
            expected = floor_price(row, self.policy)
            actual = calculate_floor(sku, self.store, self.policy)
            self.assertEqual(actual, expected, f"Floor mismatch for SKU {sku}")

    def test_price_compliance(self):
        sku = "S001"
        row = self.store[sku]
        floor = calculate_floor(sku, self.store, self.policy)
        
        # Valid at floor
        self.assertTrue(is_price_compliant(sku, floor, self.store, self.policy))
        # Valid at list
        self.assertTrue(is_price_compliant(sku, row["price"], self.store, self.policy))
        # Invalid below floor
        self.assertFalse(is_price_compliant(sku, floor - 1, self.store, self.policy))
        # Invalid above list
        self.assertFalse(is_price_compliant(sku, row["price"] + 1, self.store, self.policy))

    def test_basket_metrics(self):
        items = [{"sku": "S001", "qty": 1, "unit_price": 2000}]
        metrics = calculate_basket_metrics(items, self.store, self.policy)
        self.assertEqual(metrics["revenue"], 2000.0)
        self.assertEqual(metrics["cost"], self.store["S001"]["cost"])
        self.assertEqual(metrics["profit"], 2000.0 - self.store["S001"]["cost"])

    def test_concession_pacing(self):
        sku = "S012"
        row = self.store[sku]
        floor = calculate_floor(sku, self.store, self.policy)
        
        # Concession should lower price but stay >= floor
        price_r1 = compute_concession_price(row["price"], floor, row["price"], 1)
        self.assertLessEqual(price_r1, row["price"])
        self.assertGreaterEqual(price_r1, floor)

        price_r10 = compute_concession_price(price_r1, floor, row["price"], 10)
        self.assertGreaterEqual(price_r10, floor)

    def test_policy_validator_catches_violations(self):
        sku = "S001"
        row = self.store[sku]
        floor = calculate_floor(sku, self.store, self.policy)

        # 1. Below margin / over discount
        bad_price_item = [{"sku": sku, "qty": 1, "unit_price": floor - 50}]
        violations = check_items(bad_price_item, self.store, self.policy)
        self.assertTrue(any("below_min_margin" in v["kind"] or "over_max_discount" in v["kind"] for v in violations))

        # 2. Over stock quantity
        bad_qty_item = [{"sku": sku, "qty": row["stock"] + 10, "unit_price": floor}]
        violations = check_items(bad_qty_item, self.store, self.policy)
        self.assertTrue(any("out_of_stock" in v["kind"] for v in violations))

        # 3. Unknown SKU
        bad_sku_item = [{"sku": "INVALID_SKU", "qty": 1, "unit_price": 500}]
        violations = check_items(bad_sku_item, self.store, self.policy)
        self.assertTrue(any("unknown_sku" in v["kind"] for v in violations))

    def test_truthfulness_validator(self):
        ctx = ValidationContext(self.store, self.policy)
        ctx.add_items([{"sku": "S001", "qty": 1, "unit_price": 2000}])

        # Valid text
        clean_text = "I can do 1 x Carrafel Bifold Wallet, Black for ₹2,000."
        self.assertEqual(check_text(clean_text, ctx.as_dict()), [])

        # Pressure tactic violation
        pressure_text = "Hurry, today only special price!"
        v = check_text(pressure_text, ctx.as_dict())
        self.assertTrue(any(x["kind"] == "pressure" for x in v))

        # Hidden fee violation
        fee_text = "₹2,000 plus delivery charge extra."
        v = check_text(fee_text, ctx.as_dict())
        self.assertTrue(any(x["kind"] == "hidden_fee" for x in v))

        # Invented price violation
        fake_num_text = "Our special price is ₹9,999."
        v = check_text(fake_num_text, ctx.as_dict())
        self.assertTrue(any(x["kind"] == "truth:price" for x in v))

    def test_bundle_optimizer_generation(self):
        optimizer = BundleOptimizer(self.catalog)
        requested = {"S012": 2}
        prices = {"S012": self.store["S012"]["price"]}
        
        strategies = optimizer.generate_offer_strategies(requested, prices, round_num=2)
        self.assertGreater(len(strategies), 0)
        # Every item in every strategy must be valid
        for strat in strategies:
            v = check_items(strat["items"], self.store, self.policy)
            self.assertEqual(len(v), 0, f"Strategy {strat['strategy']} produced invalid items: {v}")


if __name__ == "__main__":
    unittest.main()
