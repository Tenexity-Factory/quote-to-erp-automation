# Quote-to-ERP Automation

A reference seed for pricing-and-quoting projects that terminate in an ERP order: a line-item
quote builder priced against tiered/contract rates, a discount-approval gate, and ERP order
write-back, with a manager pipeline view over it all.

This is the build asset behind the Tenexity Software Factory's **Quote-to-ERP Automation** recipe
— see [`AGENTS.md`](./AGENTS.md) for the architecture, what's real vs. a stand-in, and exactly
where to extend each piece before forking this into a real customer project.

## Run it

```
python3 -m venv .venv
.venv/bin/pip install fastapi uvicorn
PYTHONPATH=. .venv/bin/python -m uvicorn app.main:app --reload
```

Then, e.g.:

```
curl -X POST localhost:8000/quotes -H 'content-type: application/json' -d '{
  "customer_id": "acme-co", "owner": "rep-1",
  "items": [{"sku": "WIDGET-100", "qty": 10}]
}'
```

## Verify the reference flow end to end

```
PYTHONPATH=. .venv/bin/python scripts/verify.py
```
