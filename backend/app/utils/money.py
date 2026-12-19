"""Money helpers: all claim amounts are Decimal(14,2); never use float for money."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

_TWO = Decimal("0.01")

def _d(val, default="0") -> Decimal:
    """Parse any user/Excel value into a Decimal rounded to 2 dp (never raises)."""
    try:
        if val is None or str(val).strip() == "":
            return Decimal(default).quantize(_TWO)
        s = str(val).replace(",", "").strip()
        return Decimal(s).quantize(_TWO, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return Decimal(default).quantize(_TWO)

def _m(val, blank="") -> str:
    """Format a Numeric DB value as a 2-dp string for the JSON API."""
    if val is None:
        return blank
    return f"{_d(val):.2f}"

def _line_money(item: dict):
    """Server-authoritative money maths: diff = (Purchase - Allowed SD) per unit, total = diff * qty."""
    purchase = _d(item.get("purchase_price"))
    allowed  = _d(item.get("invoice_rate"))
    selling  = _d(item.get("claim_rate"))
    try:
        qty = int(float(item.get("quantity") or 1))
    except (ValueError, TypeError):
        qty = 1
    diff  = (purchase - allowed).quantize(_TWO)
    total = (diff * qty).quantize(_TWO)
    return purchase, allowed, selling, diff, total, qty
