"""Quote-to-ERP Automation — reference seed.

Line-item quote builder (pricing.py) -> discount-approval gate (approval.py) -> ERP order
write-back (erp/) -> manager pipeline view (GET /quotes). Everything here is deliberately thin:
each module owns one real piece of policy, main.py just wires HTTP to them. See AGENTS.md before
extending."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException

from app.approval import needs_approval
from app.erp.mock import MockERPAdapter
from app.models import LineItem, Quote, QuoteIn, QuoteStatus
from app.pricing import SKU_CATALOG, UnknownSkuError, resolve_unit_price
from app.store import QuoteStore

app = FastAPI(title="Quote-to-ERP Automation (reference seed)")

_store = QuoteStore()


def get_erp_adapter():
    """The one function a fork swaps out to connect a real ERP. Kept as a function (not a module
    global) so a real deployment can inject a per-tenant adapter instance."""
    return _mock_erp


_mock_erp = MockERPAdapter()


def _price_quote(body: QuoteIn) -> Quote:
    items: list[LineItem] = []
    subtotal = 0.0
    for line in body.items:
        try:
            unit_price = resolve_unit_price(body.customer_id, line.sku, line.qty)
        except UnknownSkuError as e:
            raise HTTPException(status_code=400, detail=str(e))
        extended = line.qty * unit_price * (1 - line.line_discount_pct)
        items.append(LineItem(**line.model_dump(), unit_price=unit_price, extended_price=extended))
        subtotal += extended
    total = subtotal * (1 - body.requested_discount_pct)
    status = QuoteStatus.pending_approval if needs_approval(subtotal, total) else QuoteStatus.open
    return Quote(
        id=_store.next_id(), customer_id=body.customer_id, owner=body.owner, items=items,
        requested_discount_pct=body.requested_discount_pct, subtotal=round(subtotal, 2),
        total=round(total, 2), status=status,
    )


@app.get("/skus")
def list_skus():
    return [{"sku": s.sku, "description": s.description, "base_price": s.base_price} for s in SKU_CATALOG.values()]


@app.post("/quotes", response_model=Quote)
def create_quote(body: QuoteIn):
    quote = _price_quote(body)
    return _store.save(quote)


@app.get("/quotes", response_model=list[Quote])
def list_quotes(status: QuoteStatus | None = None):
    """Manager pipeline view — every quote, optionally filtered to one status (e.g.
    ?status=pending_approval for the approval queue)."""
    return _store.by_status(status) if status else _store.all()


@app.get("/quotes/{quote_id}", response_model=Quote)
def get_quote(quote_id: str):
    quote = _store.get(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail=f"quote {quote_id} not found")
    return quote


@app.post("/quotes/{quote_id}/approve", response_model=Quote)
def approve_quote(quote_id: str, approved_by: str):
    quote = _store.get(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail=f"quote {quote_id} not found")
    if quote.status != QuoteStatus.pending_approval:
        raise HTTPException(status_code=409, detail=f"quote {quote_id} is '{quote.status.value}', not pending approval")
    quote.status = QuoteStatus.approved
    quote.approved_by = approved_by
    return _store.save(quote)


@app.post("/quotes/{quote_id}/win", response_model=Quote)
def win_quote(quote_id: str):
    """Write the won quote back to the ERP as an order. Refused with the real reason if the
    quote's discount is still awaiting manager approval — never silently skipped."""
    quote = _store.get(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail=f"quote {quote_id} not found")
    if quote.status == QuoteStatus.pending_approval:
        raise HTTPException(status_code=409, detail=f"quote {quote_id} needs manager approval before it can be won")
    if quote.status not in (QuoteStatus.open, QuoteStatus.approved):
        raise HTTPException(status_code=409, detail=f"quote {quote_id} is '{quote.status.value}', cannot be won")
    order_id = get_erp_adapter().write_order(quote)
    quote.status = QuoteStatus.won
    quote.order_id = order_id
    return _store.save(quote)


@app.post("/quotes/{quote_id}/lose", response_model=Quote)
def lose_quote(quote_id: str):
    quote = _store.get(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail=f"quote {quote_id} not found")
    quote.status = QuoteStatus.lost
    return _store.save(quote)
