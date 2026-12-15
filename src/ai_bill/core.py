"""Core logic for ai-bill: a local ledger for AI subscriptions and API spend.

Everything lives in one JSON file on your own machine. Nothing is uploaded,
no exchange rates are fetched or invented: conversions only use rates you
pass in explicitly, and amounts in a currency without a rate are reported
with a warning and excluded from converted totals.
"""

from __future__ import annotations

import json
import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

__all__ = [
    "DEFAULT_LEDGER_PATH",
    "add_subscription",
    "add_usage",
    "build_report",
    "empty_ledger",
    "load_ledger",
    "monthly_equivalent",
    "parse_rate",
    "renewals_within",
    "save_ledger",
]

DEFAULT_LEDGER_PATH = Path.home() / ".ai-bill.json"
CYCLES = ("monthly", "yearly")
_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def empty_ledger() -> dict:
    return {"subscriptions": [], "usage": []}


def load_ledger(path: str | Path) -> dict:
    path = Path(path).expanduser()
    if not path.exists():
        return empty_ledger()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: ledger must be a JSON object")
    ledger = empty_ledger()
    for key in ledger:
        value = data.get(key, [])
        if not isinstance(value, list):
            raise ValueError(f"{path}: {key!r} must be a list")
        ledger[key] = value
    return ledger


def save_ledger(path: str | Path, ledger: dict) -> None:
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _money(value: str | Decimal | int | float, field: str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{field} must be a number, got {value!r}") from None
    if amount < 0:
        raise ValueError(f"{field} must not be negative, got {value!r}")
    return amount


def _currency(value: str) -> str:
    code = value.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", code):
        raise ValueError(f"currency must be a 3-letter code, got {value!r}")
    return code


def _iso_date(value: str, field: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(
            f"{field} must be an ISO date (YYYY-MM-DD), got {value!r}"
        ) from None


def add_subscription(
    ledger: dict,
    name: str,
    price: str | Decimal,
    currency: str = "USD",
    cycle: str = "monthly",
    renews: str | None = None,
) -> dict:
    if cycle not in CYCLES:
        raise ValueError(f"cycle must be one of {CYCLES}, got {cycle!r}")
    entry = {
        "name": name.strip(),
        "price": str(_money(price, "price")),
        "currency": _currency(currency),
        "cycle": cycle,
        "renews": _iso_date(renews, "renews").isoformat() if renews else None,
    }
    if not entry["name"]:
        raise ValueError("name must not be empty")
    # Re-adding the same name replaces the old entry: prices change, and a
    # duplicate would double-count in reports.
    ledger["subscriptions"] = [
        s for s in ledger["subscriptions"] if s.get("name") != entry["name"]
    ]
    ledger["subscriptions"].append(entry)
    return entry


def add_usage(
    ledger: dict,
    name: str,
    amount: str | Decimal,
    currency: str = "USD",
    on: str | None = None,
    note: str = "",
) -> dict:
    entry = {
        "name": name.strip(),
        "amount": str(_money(amount, "amount")),
        "currency": _currency(currency),
        "date": _iso_date(on, "date").isoformat() if on else date.today().isoformat(),
        "note": note,
    }
    if not entry["name"]:
        raise ValueError("name must not be empty")
    ledger["usage"].append(entry)
    return entry


def monthly_equivalent(subscription: dict) -> Decimal:
    """Monthly-equivalent cost: yearly plans are amortized over 12 months."""
    price = _money(subscription["price"], "price")
    if subscription.get("cycle") == "yearly":
        return price / Decimal(12)
    return price


def parse_rate(text: str) -> tuple[str, Decimal]:
    """Parse 'KRW=0.00072' meaning 1 KRW = 0.00072 units of base currency."""
    if "=" not in text:
        raise ValueError(f"rate must look like KRW=0.00072, got {text!r}")
    code, _, value = text.partition("=")
    rate = _money(value.strip(), "rate")
    if rate == 0:
        raise ValueError("rate must be positive")
    return _currency(code), rate


def renewals_within(
    ledger: dict, today: date, days: int = 30
) -> list[dict]:
    """Subscriptions renewing in [today, today + days], soonest first."""
    horizon = today + timedelta(days=days)
    upcoming = []
    for sub in ledger["subscriptions"]:
        if not sub.get("renews"):
            continue
        renews = _iso_date(sub["renews"], "renews")
        if today <= renews <= horizon:
            upcoming.append({**sub, "renews": renews.isoformat(),
                             "days_until": (renews - today).days})
    return sorted(upcoming, key=lambda s: s["renews"])


def build_report(
    ledger: dict,
    month: str | None = None,
    base: str = "USD",
    rates: dict[str, Decimal] | None = None,
    today: date | None = None,
) -> dict:
    """Build a monthly report. Amounts without a rate warn and are excluded
    from converted totals; they are never converted with an invented rate."""
    today = today or date.today()
    month = month or today.strftime("%Y-%m")
    if not _MONTH_RE.match(month):
        raise ValueError(f"month must look like 2026-12, got {month!r}")
    base = _currency(base)
    rates = dict(rates or {})
    rates[base] = Decimal(1)
    warnings: list[str] = []

    def convert(amount: Decimal, currency: str, what: str) -> Decimal | None:
        rate = rates.get(currency)
        if rate is None:
            warnings.append(
                f"{what}: no rate for {currency} -> {base}; "
                f"excluded from totals (pass --rate {currency}=...)"
            )
            return None
        return amount * rate

    subscriptions = []
    sub_total = Decimal(0)
    for sub in ledger["subscriptions"]:
        monthly = monthly_equivalent(sub)
        converted = convert(monthly, sub["currency"], sub["name"])
        if converted is not None:
            sub_total += converted
        subscriptions.append({
            "name": sub["name"],
            "cycle": sub.get("cycle", "monthly"),
            "price": _money(sub["price"], "price"),
            "currency": sub["currency"],
            "monthly": monthly,
            "monthly_base": converted,
            "renews": sub.get("renews"),
        })

    usage_by_provider: dict[str, dict] = {}
    usage_total = Decimal(0)
    for entry in ledger["usage"]:
        if not entry["date"].startswith(month):
            continue
        bucket = usage_by_provider.setdefault(entry["name"], {
            "name": entry["name"], "entries": 0,
            "by_currency": {}, "total_base": Decimal(0),
        })
        amount = _money(entry["amount"], "amount")
        bucket["entries"] += 1
        bucket["by_currency"][entry["currency"]] = (
            bucket["by_currency"].get(entry["currency"], Decimal(0)) + amount
        )
        converted = convert(amount, entry["currency"], entry["name"])
        if converted is not None:
            bucket["total_base"] += converted
            usage_total += converted

    return {
        "month": month,
        "base": base,
        "subscriptions": subscriptions,
        "subscriptions_total_base": sub_total,
        "usage": sorted(usage_by_provider.values(), key=lambda b: b["name"]),
        "usage_total_base": usage_total,
        "grand_total_base": sub_total + usage_total,
        "renewals": renewals_within(ledger, today, days=30),
        "warnings": warnings,
    }
