"""ai-bill: a local ledger for AI subscriptions and API spend."""

from .core import (
    add_subscription,
    add_usage,
    build_report,
    load_ledger,
    monthly_equivalent,
    renewals_within,
    save_ledger,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "add_subscription",
    "add_usage",
    "build_report",
    "load_ledger",
    "monthly_equivalent",
    "renewals_within",
    "save_ledger",
]
