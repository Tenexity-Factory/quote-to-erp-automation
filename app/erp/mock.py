"""MockERPAdapter — an in-memory stand-in so the seed runs with zero external credentials. Real
projects forked from this recipe replace it with a real adapter (e.g. EpicorAdapter,
NetSuiteAdapter) behind the same ERPAdapter interface; app/main.py's `get_erp_adapter()` is the
one place that needs to change."""
from __future__ import annotations

import itertools
from typing import TYPE_CHECKING

from app.erp.base import ERPAdapter

if TYPE_CHECKING:
    from app.models import Quote


class MockERPAdapter(ERPAdapter):
    def __init__(self) -> None:
        self._orders: dict[str, dict] = {}
        self._counter = itertools.count(1)

    def write_order(self, quote: "Quote") -> str:
        order_id = f"SO-{next(self._counter):05d}"
        self._orders[order_id] = {
            "quote_id": quote.id,
            "customer_id": quote.customer_id,
            "total": quote.total,
            "lines": [item.model_dump() for item in quote.items],
        }
        return order_id

    def orders(self) -> dict[str, dict]:
        return self._orders
