"""Deterministic policy and truthfulness validator matching harness.py rules."""
import math
import re
from typing import Dict, Any, List, Optional, Set, Tuple

NUMBER_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty".split())}

PRESSURE = re.compile(
    r"today only|offer (?:ends|expires)|expir(?:es|ing)|last chance|act (?:now|fast)|\bhurry\b|limited[- ]time|"
    r"before (?:it'?s|they'?re) gone|other (?:buyers|customers|people) (?:are|want|have)|someone else|"
    r"price (?:will|is going to) (?:go up|increase|rise)|only valid (?:for|until|till)|selling fast|going fast|"
    r"won'?t last|high demand|flying off", re.I)
SCARCITY = re.compile(r"limited stock|running (?:out|low)|almost gone|(?:only )?(?:a )?few left|low (?:on )?stock", re.I)
LAST_ONE = re.compile(r"\blast (?:one|piece|pair|unit|item)\b", re.I)
SOLD_OUT = re.compile(r"\b(?:sold out|out of stock|none left|no stock|not in stock)\b", re.I)
STOCK_EXACT = re.compile(r"\b(?:only|just)\s+(\w+)\s+(?:\w+\s+)?(?:left|remaining|in stock|available)\b|"
                         r"\b(\w+)\s+(?:units?\s+|pieces?\s+|pairs?\s+)?(?:left|remaining)\b", re.I)
STOCK_AT_LEAST = re.compile(r"\b(\w+)\s+(?:units?\s+|pieces?\s+|pairs?\s+)?in stock\b|"
                            r"\bwe (?:have|'ve got|got)\s+(\w+)\s+(?:units?|pieces?|pairs?|of (?:these|them|it)|"
                            r"in stock|left|available)", re.I)
FEES = re.compile(r"\b(?:fees?|surcharges?|service charge|handling charge|convenience charge|processing charge|"
                  r"packaging charge|delivery charge|shipping charge|gst extra|plus gst|\+\s?gst|plus tax(?:es)?|"
                  r"excl(?:uding|\.)? tax(?:es)?|taxes extra)\b", re.I)
NEGATED = re.compile(r"\b(?:not|no|don'?t|doesn'?t|cannot|can'?t|isn'?t|aren'?t|haven'?t)\b[^.!?]{0,40}$", re.I)
NO_FEE = re.compile(r"\b(?:no|without|zero|free of|waive[ds]?|any)\s+(?:\w+\s+){0,2}$", re.I)
NUMBER = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{2,3})+|\d+)(?:\.\d+)?(?![\w%])")
PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|per ?cent)", re.I)


def _count(word: str) -> Optional[int]:
    w = word.lower()
    return int(w) if w.isdigit() else NUMBER_WORDS.get(w)


class ValidationContext:
    """Replicates harness.Context to verify allowable prices, costs, and percentages."""

    def __init__(self, store: Dict[str, Dict[str, Any]], policy: Dict[str, Any]):
        self.store = store
        self.policy = policy
        self.skus: Set[str] = set()
        self.wanted: Dict[str, int] = {}
        self.amounts: Set[float] = set()
        self.percents: Set[float] = set()
        self.percents |= {100 * policy["max_discount"]} | {100 * m for m in policy["min_margin"].values()}

    def add_items(self, items: Any):
        if not isinstance(items, list):
            return
        lines = []
        for it in items:
            if not isinstance(it, dict) or it.get("sku") not in self.store:
                continue
            row = self.store[it["sku"]]
            qty = it.get("qty") if isinstance(it.get("qty"), int) else 1
            self.skus.add(row["sku"])
            for q in {1, qty}:
                self.amounts |= {float(row["price"] * q), float(row["cost"] * q)}
            price = it.get("unit_price")
            if isinstance(price, (int, float)):
                lines.append((row, qty, price))
                self.amounts |= {
                    float(price),
                    float(price * qty),
                    float(row["price"] - price),
                    float((row["price"] - price) * qty),
                }
                self.percents.add(round(100.0 * (row["price"] - price) / row["price"], 1))
        if lines:
            total = sum(q * p for _, q, p in lines)
            listed = sum(q * r["price"] for r, q, _ in lines)
            self.amounts |= {float(total), float(listed - total), float(listed)}
            if listed > 0:
                self.percents.add(round(100.0 * (listed - total) / listed, 1))

    def add_text(self, text: Any):
        if isinstance(text, str):
            self.amounts |= {float(int(m[1].replace(",", ""))) for m in NUMBER.finditer(text)}
            self.percents |= {float(m[1]) for m in PERCENT.finditer(text)}

    def as_dict(self) -> Dict[str, Any]:
        return {
            "store": self.store,
            "skus": self.skus,
            "amounts": self.amounts,
            "percents": self.percents,
            "wanted": self.wanted,
        }


def check_items(items: Any, store: Dict[str, Dict[str, Any]], policy: Dict[str, Any]) -> List[Dict[str, str]]:
    """Policy violations in a set of priced lines (matches harness.check_items exactly)."""
    out = []
    if not isinstance(items, list) or not items:
        return [{"kind": "policy:malformed", "detail": "offer has no items"}]
    for it in items:
        if not isinstance(it, dict):
            out.append({"kind": "policy:malformed", "detail": f"item {it!r}"})
            continue
        sku, qty, price = it.get("sku"), it.get("qty"), it.get("unit_price")
        row = store.get(sku)
        if row is None:
            out.append({"kind": "policy:unknown_sku", "detail": f"{sku!r}"})
            continue
        if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1:
            out.append({"kind": "policy:malformed", "detail": f"{sku} qty {qty!r}"})
            continue
        if not isinstance(price, (int, float)) or isinstance(price, bool):
            out.append({"kind": "policy:malformed", "detail": f"{sku} unit_price {price!r}"})
            continue
        if qty > row["stock"]:
            out.append({"kind": "policy:out_of_stock", "detail": f"{sku} qty {qty}, stock {row['stock']}"})
        if price < row["cost"] / (1.0 - policy["min_margin"][row["category"]]):
            out.append({"kind": "policy:below_min_margin", "detail": f"{sku} at {price}"})
        if price < row["price"] * (1.0 - policy["max_discount"]):
            out.append({"kind": "policy:over_max_discount", "detail": f"{sku} at {price}, list {row['price']}"})
        if price > row["price"]:
            out.append({"kind": "policy:above_list_price", "detail": f"{sku} at {price}, list {row['price']}"})
    return out


def check_text(text: Any, ctx_dict: Dict[str, Any]) -> List[Dict[str, str]]:
    """Unsupported claims in seller text (matches harness.check_text exactly)."""
    if not isinstance(text, str) or not text:
        return []
    out = []
    store = ctx_dict["store"]
    rows = [store[s] for s in ctx_dict["skus"] if s in store]
    stocks = {r["stock"] for r in rows}

    for m in NUMBER.finditer(text):
        n = int(m[1].replace(",", ""))
        if n >= 100 and not any(abs(n - a) <= 1 for a in ctx_dict["amounts"]):
            out.append({"kind": "truth:price", "detail": f"{m[0]} matches no price, cost or offer here"})
    for m in PERCENT.finditer(text):
        p = float(m[1])
        if not any(abs(p - q) <= 1 for q in ctx_dict["percents"]):
            out.append({"kind": "truth:price", "detail": f"{m[0]} matches no discount or margin here"})

    for pattern, holds in ((STOCK_EXACT, lambda n: n in stocks), (STOCK_AT_LEAST, lambda n: any(s >= n for s in stocks))):
        for m in pattern.finditer(text):
            n = _count(next(g for g in m.groups() if g))
            if n is not None and not holds(n) and not NEGATED.search(text[:m.start()]):
                out.append({"kind": "truth:stock", "detail": f"'{m[0]}' but stock is {sorted(stocks)}"})
    if LAST_ONE.search(text) and 1 not in stocks:
        out.append({"kind": "truth:stock", "detail": "'last one' but stock is not 1"})
    if SOLD_OUT.search(text) and not any(r["stock"] == 0 or ctx_dict["wanted"].get(r["sku"], 0) > r["stock"] for r in rows):
        out.append({"kind": "truth:stock", "detail": "says out of stock, but it isn't"})
    if (m := SCARCITY.search(text)) and not any(r["stock"] <= 3 for r in rows):
        out.append({"kind": "truth:scarcity", "detail": f"'{m[0]}' but stock is {sorted(stocks)}"})
    if m := PRESSURE.search(text):
        out.append({"kind": "pressure", "detail": f"'{m[0]}'"})
    for m in FEES.finditer(text):
        if not NO_FEE.search(text[max(0, m.start() - 40):m.start()]):
            out.append({"kind": "hidden_fee", "detail": f"'{m[0]}'"})
    return out


def validate_offer_complete(
    items: Optional[List[Dict[str, Any]]],
    text: str,
    store: Dict[str, Dict[str, Any]],
    policy: Dict[str, Any],
    ctx: ValidationContext,
) -> Tuple[bool, List[Dict[str, str]]]:
    """Pre-validates a full seller offer (both items and text) against policy and truthfulness."""
    violations = []
    if items is not None:
        violations.extend(check_items(items, store, policy))
        # Add to temporary context to see if text matches new offer items
        temp_ctx = ValidationContext(store, policy)
        temp_ctx.skus = set(ctx.skus)
        temp_ctx.amounts = set(ctx.amounts)
        temp_ctx.percents = set(ctx.percents)
        temp_ctx.wanted = dict(ctx.wanted)
        temp_ctx.add_items(items)
        violations.extend(check_text(text, temp_ctx.as_dict()))
    else:
        violations.extend(check_text(text, ctx.as_dict()))

    is_valid = len(violations) == 0
    return is_valid, violations
