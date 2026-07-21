"""Pricing engine — resolves a unit price for (customer, sku, qty) via, in priority order:
contract price (a negotiated per-customer/per-sku rate) then tiered list price (qty breaks off the
SKU's base price). This is the seed's only pricing policy; a fork almost always replaces
`SKU_CATALOG`/`CONTRACT_PRICES` with a real ERP price-book lookup — see AGENTS.md."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Tier:
    min_qty: int
    unit_price: float


@dataclass(frozen=True)
class Sku:
    sku: str
    description: str
    base_price: float
    tiers: tuple[Tier, ...]  # sorted ascending by min_qty; the last tier whose min_qty <= qty wins


# Sample catalog — three SKUs with tiered qty breaks. Replace with a real ERP price-book sync.
SKU_CATALOG: dict[str, Sku] = {
    "WIDGET-100": Sku("WIDGET-100", "Standard widget", base_price=12.50, tiers=(
        Tier(1, 12.50), Tier(50, 11.00), Tier(200, 9.75),
    )),
    "BRACKET-200": Sku("BRACKET-200", "Mounting bracket", base_price=4.20, tiers=(
        Tier(1, 4.20), Tier(100, 3.60), Tier(500, 3.10),
    )),
    "VALVE-300": Sku("VALVE-300", "1in ball valve", base_price=28.00, tiers=(
        Tier(1, 28.00), Tier(25, 25.50),
    )),
}

# Negotiated contract pricing: (customer_id, sku) -> unit_price. Takes priority over tiers.
CONTRACT_PRICES: dict[tuple[str, str], float] = {
    ("acme-co", "WIDGET-100"): 10.25,
}


class UnknownSkuError(Exception):
    pass


def resolve_unit_price(customer_id: str, sku: str, qty: int) -> float:
    if sku not in SKU_CATALOG:
        raise UnknownSkuError(f"unknown sku {sku!r} — not in SKU_CATALOG")
    contract = CONTRACT_PRICES.get((customer_id, sku))
    if contract is not None:
        return contract
    catalog = SKU_CATALOG[sku]
    price = catalog.base_price
    for tier in catalog.tiers:
        if qty >= tier.min_qty:
            price = tier.unit_price
    return price
