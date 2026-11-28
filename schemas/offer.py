"""Schemas for seller offers and item lines."""
from typing import List, Optional
from pydantic import BaseModel, Field


class OfferItem(BaseModel):
    sku: str
    qty: int
    unit_price: float


class SellerResponse(BaseModel):
    type: str  # "offer", "accept", "walk_away", "message"
    items: Optional[List[OfferItem]] = None
    text: str = ""
    round: Optional[int] = None

    def to_dict(self) -> dict:
        out = {"type": self.type, "text": self.text}
        if self.items is not None:
            out["items"] = [it.model_dump() if hasattr(it, "model_dump") else dict(it) for it in self.items]
        if self.round is not None:
            out["round"] = self.round
        return out
