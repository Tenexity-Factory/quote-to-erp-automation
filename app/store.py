"""In-memory quote store — the seed's whole "database". A fork almost always swaps this for real
persistence (Postgres, etc.); it's kept as a single small class so that swap is a one-file change.
Also backs the manager pipeline view (list_by_status / all())."""
from __future__ import annotations

import itertools

from app.models import Quote, QuoteStatus


class QuoteStore:
    def __init__(self) -> None:
        self._quotes: dict[str, Quote] = {}
        self._counter = itertools.count(1)

    def next_id(self) -> str:
        return f"Q-{next(self._counter):05d}"

    def save(self, quote: Quote) -> Quote:
        self._quotes[quote.id] = quote
        return quote

    def get(self, quote_id: str) -> Quote | None:
        return self._quotes.get(quote_id)

    def all(self) -> list[Quote]:
        return list(self._quotes.values())

    def by_status(self, status: QuoteStatus) -> list[Quote]:
        return [q for q in self._quotes.values() if q.status == status]
