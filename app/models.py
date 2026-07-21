"""Domain models — a quote is a customer + line items priced against the SKU catalog. Kept as
plain pydantic models (no ORM) so a fork can swap in whatever persistence it needs; see AGENTS.md
"Extension points" for where a real database replaces store.py's in-memory dict."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class QuoteStatus(str, Enum):
    open = "open"                    # being built, editable
    pending_approval = "pending_approval"  # discount over threshold, awaiting a manager
    approved = "approved"             # manager cleared the discount; ready to win
    won = "won"                       # customer accepted; written back to the ERP as an order
    lost = "lost"


class LineItemIn(BaseModel):
    sku: str
    qty: int = Field(gt=0)
    # Manual per-line discount off the computed unit price, e.g. 0.10 = 10% off. Optional — most
    # discounting happens at the quote level via `requested_discount_pct` instead.
    line_discount_pct: float = 0.0


class LineItem(LineItemIn):
    unit_price: float       # resolved by pricing.py (tier break or contract price)
    extended_price: float   # qty * unit_price * (1 - line_discount_pct)


class QuoteIn(BaseModel):
    customer_id: str
    owner: str                          # sales rep creating the quote
    items: list[LineItemIn]
    requested_discount_pct: float = 0.0  # additional quote-level discount the rep is asking for


class Quote(BaseModel):
    id: str
    customer_id: str
    owner: str
    items: list[LineItem]
    requested_discount_pct: float
    subtotal: float
    total: float
    status: QuoteStatus
    approved_by: str | None = None
    order_id: str | None = None   # set once won() writes the order back to the ERP
