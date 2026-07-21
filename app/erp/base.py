"""ERPAdapter — the one seam a fork implements to connect a real ERP (Epicor, SAP Business One,
NetSuite, ...). write_order() is called exactly once, when a quote is won; it must return a
provider-native order id. See AGENTS.md's "Extension points" for how to wire a new adapter."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Quote


class ERPAdapter(ABC):
    @abstractmethod
    def write_order(self, quote: "Quote") -> str:
        """Post a won quote as an order in the ERP. Returns the ERP's order id."""
        raise NotImplementedError
