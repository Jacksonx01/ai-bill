"""Command line interface for ai-bill."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from . import __version__
from .core import (
    DEFAULT_LEDGER_PATH,
    add_subscription,
    add_usage,
    build_report,
    load_ledger,
    parse_rate,
    save_ledger,
)


def _fmt(amount: Decimal | None) -> str:
    return "-" if amount is None else f"{amount:,.2f}"


def _ledger_path(args: argparse.Namespace) -> Path:
    return Path(args.file).expanduser() if args.file else DEFAULT_LEDGER_PATH


def _cmd_add_sub(args: argparse.Namespace) -> int:
    path = _ledger_path(args)
    ledger = load_ledger(path)
    entry = add_subscription(
        ledger, args.name, args.price, args.currency, args.cycle, args.renews
    )
    save_ledger(path, ledger)
    renews = f", renews {entry['renews']}" if entry["renews"] else ""
    print(f"saved subscription {entry['name']}: {entry['price']} "
          f"{entry['currency']}/{entry['cycle']}{renews} -> {path}")
    return 0


def _cmd_add_usage(args: argparse.Namespace) -> int:
    path = _ledger_path(args)
    ledger = load_ledger(path)
    entry = add_usage(
        ledger, args.name, args.amount, args.currency, args.date, args.note
    )
    save_ledger(path, ledger)
    print(f"saved usage {entry['name']}: {entry['amount']} "
          f"{entry['currency']} on {entry['date']} -> {path}")
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    ledger = load_ledger(_ledger_path(args))
    print("Subscriptions:")
    if not ledger["subscriptions"]:
        print("  (none)")
    for sub in ledger["subscriptions"]:
        renews = f"  renews {sub['renews']}" if sub.get("renews") else ""
        print(f"  {sub['name']}: {sub['price']} {sub['currency']}"
              f"/{sub.get('cycle', 'monthly')}{renews}")
    print("Recent usage:")
    recent = sorted(ledger["usage"], key=lambda e: e["date"], reverse=True)[:10]
    if not recent:
        print("  (none)")
    for entry in recent:
        note = f"  {entry['note']}" if entry.get("note") else ""
        print(f"  {entry['date']}  {entry['name']}: {entry['amount']} "
              f"{entry['currency']}{note}")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    ledger = load_ledger(_ledger_path(args))
    rates = dict(parse_rate(r) for r in args.rate)
    today = date.fromisoformat(args.today) if args.today else None
    report = build_report(ledger, args.month, args.base, rates, today)
    base = report["base"]

    print(f"AI bill report for {report['month']} (base: {base})")
    print("\nSubscriptions (monthly equivalent):")
    if not report["subscriptions"]:
        print("  (none)")
    for sub in report["subscriptions"]:
        print(f"  {sub['name']}: {_fmt(sub['monthly'])} {sub['currency']}"
              f"/month = {_fmt(sub['monthly_base'])} {base}")
    print(f"  Subscriptions total: "
          f"{_fmt(report['subscriptions_total_base'])} {base}")

    print(f"\nAPI / usage in {report['month']}:")
    if not report["usage"]:
        print("  (none)")
    for bucket in report["usage"]:
        native = ", ".join(
            f"{_fmt(amount)} {code}"
            for code, amount in sorted(bucket["by_currency"].items())
        )
        noun = "entry" if bucket["entries"] == 1 else "entries"
        print(f"  {bucket['name']}: {native} "
              f"({bucket['entries']} {noun}) = "
              f"{_fmt(bucket['total_base'])} {base}")
    print(f"  Usage total: {_fmt(report['usage_total_base'])} {base}")

    print(f"\nGrand total: {_fmt(report['grand_total_base'])} {base}")

    print("\nRenewals in the next 30 days:")
    if not report["renewals"]:
        print("  (none)")
    for sub in report["renewals"]:
        print(f"  {sub['renews']} ({sub['days_until']}d)  {sub['name']}: "
              f"{sub['price']} {sub['currency']}")

    for warning in report["warnings"]:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ai-bill",
        description="Local ledger for AI subscriptions and API spend. "
                    "Data stays in one JSON file on your machine.")
    parser.add_argument("--version", action="version",
                        version=f"ai-bill {__version__}")
    parser.add_argument("--file", help="ledger JSON file "
                                       "(default: ~/.ai-bill.json)")
    sub = parser.add_subparsers(dest="command", required=True)

    file_arg = argparse.ArgumentParser(add_help=False)
    file_arg.add_argument("--file", default=argparse.SUPPRESS,
                          help="ledger JSON file (default: ~/.ai-bill.json)")

    add_sub = sub.add_parser("add-sub", parents=[file_arg],
                             help="add or update a subscription")
    add_sub.add_argument("name")
    add_sub.add_argument("--price", required=True, help="price per cycle")
    add_sub.add_argument("--currency", default="USD")
    add_sub.add_argument("--cycle", choices=["monthly", "yearly"],
                         default="monthly")
    add_sub.add_argument("--renews", help="next renewal date, YYYY-MM-DD")
    add_sub.set_defaults(func=_cmd_add_sub)

    add_usage = sub.add_parser("add-usage", parents=[file_arg],
                               help="record an API/usage charge")
    add_usage.add_argument("name")
    add_usage.add_argument("--amount", required=True)
    add_usage.add_argument("--currency", default="USD")
    add_usage.add_argument("--date", help="YYYY-MM-DD (default: today)")
    add_usage.add_argument("--note", default="")
    add_usage.set_defaults(func=_cmd_add_usage)

    list_cmd = sub.add_parser("list", parents=[file_arg],
                              help="show subscriptions and recent usage")
    list_cmd.set_defaults(func=_cmd_list)

    report = sub.add_parser("report", parents=[file_arg],
                            help="monthly report in a base currency")
    report.add_argument("--month", help="YYYY-MM (default: current month)")
    report.add_argument("--base", default="USD", help="base currency code")
    report.add_argument("--rate", action="append", default=[],
                        metavar="CODE=RATE",
                        help="1 CODE = RATE base units, e.g. KRW=0.00072; "
                             "repeatable. No rate is ever invented.")
    report.add_argument("--today", help="override today (YYYY-MM-DD), "
                                        "mainly for testing")
    report.set_defaults(func=_cmd_report)

    args = parser.parse_args(argv)
    # --file may appear before or after the subcommand; subcommand wins.
    try:
        return args.func(args)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
