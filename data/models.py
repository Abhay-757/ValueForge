"""Data models for store inventory and policies."""
from typing import Dict, Optional
from pydantic import BaseModel


class StoreProduct(BaseModel):
    sku: str
    name: str
    category: str
    brand: str
    price: int  # List price in rupees
    cost: int   # Cost in rupees
    stock: int  # Available inventory


class StorePolicy(BaseModel):
    currency: str = "INR"
    max_rounds: int = 10
    max_discount: float = 0.25
    min_margin: Dict[str, float]
    notes: Optional[Dict[str, str]] = None
