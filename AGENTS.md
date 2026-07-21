# AGENTS.md — Quote-to-ERP Automation (recipe seed)

This repo is a **fork-and-extend seed**, not a finished product. It is the build asset behind the
Tenexity Software Factory's "Quote-to-ERP Automation" recipe: a build agent clones this repo as
the starting point for a real customer project and extends it — it does not scaffold from
scratch. Read this file before touching anything; it names what's real, what's a stand-in, and
exactly where to extend each piece.

## What this seed actually does (all of it real, runnable — see "Verifying" below)

1. **Line-item quote builder** (`app/models.py`, `POST /quotes`) — a quote is a customer + a list
   of SKU/qty line items.
2. **Tiered & contract pricing** (`app/pricing.py`) — each line resolves a unit price: a
   negotiated per-customer contract price if one exists, else the SKU's qty-tier break.
3. **Discount-approval gate** (`app/approval.py`) — a quote whose effective discount exceeds
   `DISCOUNT_APPROVAL_THRESHOLD` (15%) lands in `pending_approval`; `POST /quotes/{id}/win` refuses
   with the real reason ("needs manager approval before it can be won") until
   `POST /quotes/{id}/approve` clears it. This is a fact gate (is the discount over the number?),
   not a workflow engine — keep it that way if you extend it.
4. **ERP order write-back** (`app/erp/`) — winning a quote calls `ERPAdapter.write_order()`, which
   posts the order and returns the ERP's order id. `MockERPAdapter` (`app/erp/mock.py`) is an
   in-memory stand-in so this seed runs with zero external credentials.
5. **Manager pipeline view** (`GET /quotes?status=...`) — every quote, filterable by status
   (`open`, `pending_approval`, `approved`, `won`, `lost`).

## Architecture

```
app/
  models.py    domain types (Quote, LineItem, QuoteStatus) — pydantic, no ORM
  pricing.py   SKU catalog + contract-price table + resolve_unit_price()
  approval.py  the one discount-threshold fact check
  store.py     in-memory QuoteStore — the seed's whole "database"
  erp/
    base.py    ERPAdapter — the interface a real ERP connector implements
    mock.py    MockERPAdapter — in-memory stand-in, used by default
  main.py      FastAPI routes; wires the pieces above, owns no policy of its own
scripts/
  verify.py    runnable smoke script (create → price → approve → win → pipeline view);
               this repo intentionally ships no unit-test suite — a forked project's own
               build agent picks whatever test strategy that project needs.
```

Each module owns exactly one real piece of policy. Keep it that way: don't grow `main.py` into
holding business logic, and don't add a second place that computes a price or an approval
decision.

## Extension points (read this before writing any new code)

- **Real ERP connector.** Implement a new class in `app/erp/` subclassing `ERPAdapter`
  (`write_order(quote) -> str`). Wire it in `app/main.py`'s `get_erp_adapter()` — that is the
  *only* place that should need to change. Known target systems for this recipe: Epicor, SAP
  Business One, NetSuite.
- **Real price book.** Replace `SKU_CATALOG` / `CONTRACT_PRICES` in `app/pricing.py` with a real
  lookup (ERP price-book sync, a database table, etc.) behind the same
  `resolve_unit_price(customer_id, sku, qty) -> float` signature.
- **Real persistence.** Replace `app/store.py`'s in-memory dict with a real database. Nothing else
  needs to change — every caller goes through `QuoteStore`'s four methods.
- **Approval policy.** `DISCOUNT_APPROVAL_THRESHOLD` in `app/approval.py` is a single constant by
  design (a mechanical fact check per the factory's "gates check facts, not judgment" rule). If a
  project needs per-customer or per-role thresholds, extend `needs_approval()`'s signature — don't
  bolt on a separate approval workflow engine.
- **Customer accounts / auth / a real UI.** Out of scope for this seed on purpose — it is an API
  only. A forked project adds whatever frontend and auth its actual customer needs.

## Non-goals (don't "fix" these — they're deliberate)

- No database — `store.py`'s in-memory dict is meant to be replaced, not extended.
- No real ERP call — `MockERPAdapter` is meant to be replaced, not made "more realistic" in place.
- No auth/multi-tenant isolation — this is a single-tenant reference seed.
- No unit-test suite — see `scripts/verify.py`'s docstring.

## Verifying this seed still works

```
python3 -m venv .venv && .venv/bin/pip install fastapi uvicorn
PYTHONPATH=. .venv/bin/python scripts/verify.py
```

Should print `OK` for every check and end with `All checks passed.` This is what was run before
this repo was registered as a recipe's build seed, and what should be run again after any change
to `app/`.
