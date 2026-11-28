"""Loader for store.csv inventory data."""
import csv
from pathlib import Path
from typing import Dict, Any

HERE = Path(__file__).resolve().parent.parent


def load_store_dict(csv_path: Path = HERE / "store.csv") -> Dict[str, Dict[str, Any]]:
    """Loads store.csv and returns dictionary of sku -> dict."""
    with open(csv_path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return {
        r["sku"]: {
            "sku": r["sku"],
            "name": r["name"],
            "category": r["category"],
            "brand": r["brand"],
            "price": int(r["price"]),
            "cost": int(r["cost"]),
            "stock": int(r["stock"]),
        }
        for r in rows
    }
