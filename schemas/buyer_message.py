"""Schemas for parsing and typing buyer messages."""
from typing import Optional, List, Any
from pydantic import BaseModel, Field


class BuyerItem(BaseModel):
    sku: str
    qty: int
    unit_price: Optional[float] = None


class BuyerMessage(BaseModel):
    type: str
    round: int = 1
    items: Optional[List[BuyerItem]] = None
    text: Optional[str] = ""
    raw: Optional[dict] = Field(default_factory=dict)
