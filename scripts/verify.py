#!/usr/bin/env python3
"""Smoke-drives the full quote -> approval -> ERP write-back flow against an in-process
TestClient. Not a unit-test suite (this seed has none by design — a fork's own build agent adds
whatever test strategy that project needs) — it's a runnable proof that the reference flow works
end to end before this repo is trusted as a recipe's build seed. Run: python scripts/verify.py
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def check(label: str, cond: bool):
    print(f"{'OK  ' if cond else 'FAIL'} {label}")
    if not cond:
        raise SystemExit(1)


# 1. A small, in-threshold quote goes straight to 'open' and can be won immediately.
r = client.post("/quotes", json={
    "customer_id": "walk-in", "owner": "rep-1",
    "items": [{"sku": "WIDGET-100", "qty": 10}],
})
check("create small quote -> 200", r.status_code == 200)
q = r.json()
check("small quote status == open", q["status"] == "open")
check("small quote priced at base tier (12.50)", q["items"][0]["unit_price"] == 12.50)

r = client.post(f"/quotes/{q['id']}/win")
check("win an open quote -> 200", r.status_code == 200)
won = r.json()
check("won quote has an order_id", won["order_id"] and won["order_id"].startswith("SO-"))

# 2. A big quote hits the tiered price break.
r = client.post("/quotes", json={
    "customer_id": "walk-in", "owner": "rep-1",
    "items": [{"sku": "WIDGET-100", "qty": 250}],
})
check("large-qty quote priced at top tier (9.75)", r.json()["items"][0]["unit_price"] == 9.75)

# 3. Contract pricing overrides the tier for the contracted customer.
r = client.post("/quotes", json={
    "customer_id": "acme-co", "owner": "rep-2",
    "items": [{"sku": "WIDGET-100", "qty": 10}],
})
check("contract customer gets contract price (10.25)", r.json()["items"][0]["unit_price"] == 10.25)

# 4. A steep discount trips the approval gate; winning it before approval is refused with the
#    real reason (never silently skipped).
r = client.post("/quotes", json={
    "customer_id": "walk-in", "owner": "rep-1",
    "items": [{"sku": "VALVE-300", "qty": 5}],
    "requested_discount_pct": 0.25,
})
big = r.json()
check("25% discount -> pending_approval", big["status"] == "pending_approval")

r = client.post(f"/quotes/{big['id']}/win")
check("winning before approval -> 409", r.status_code == 409)
check("409 names the real reason", "manager approval" in r.json()["detail"])

r = client.post(f"/quotes/{big['id']}/approve", params={"approved_by": "manager-1"})
check("manager approves -> 200, status approved", r.status_code == 200 and r.json()["status"] == "approved")

r = client.post(f"/quotes/{big['id']}/win")
check("win after approval -> 200 with order_id", r.status_code == 200 and r.json()["order_id"])

# 5. Manager pipeline view reflects real state.
r = client.get("/quotes", params={"status": "won"})
check("pipeline view: 2 won quotes", len(r.json()) == 2)

# 6. Unknown SKU is refused with the real reason, not a silent 500 or a fabricated price.
r = client.post("/quotes", json={
    "customer_id": "walk-in", "owner": "rep-1",
    "items": [{"sku": "NOT-A-REAL-SKU", "qty": 1}],
})
check("unknown sku -> 400", r.status_code == 400)
check("400 names the real sku", "NOT-A-REAL-SKU" in r.json()["detail"])

print("\nAll checks passed.")
