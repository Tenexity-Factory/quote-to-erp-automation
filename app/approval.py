"""Discount-approval gate — a mechanical fact check (is the effective discount over the
threshold?), not a judgment call, so it stays a plain function rather than a workflow engine.
DISCOUNT_APPROVAL_THRESHOLD is the one knob; a fork commonly makes it per-customer or per-role
instead of a single constant — see AGENTS.md."""

DISCOUNT_APPROVAL_THRESHOLD = 0.15  # >15% effective discount requires manager approval


def effective_discount_pct(subtotal: float, total: float) -> float:
    if subtotal <= 0:
        return 0.0
    return 1 - (total / subtotal)


def needs_approval(subtotal: float, total: float) -> bool:
    return effective_discount_pct(subtotal, total) > DISCOUNT_APPROVAL_THRESHOLD
