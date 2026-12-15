import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from ai_bill import (
    add_subscription,
    add_usage,
    build_report,
    load_ledger,
    monthly_equivalent,
    renewals_within,
    save_ledger,
)
from ai_bill.cli import main
from ai_bill.core import empty_ledger, parse_rate

TODAY = date(2026, 12, 15)


def sample_ledger():
    ledger = empty_ledger()
    add_subscription(ledger, "ChatGPT Plus", "20", "USD", "monthly",
                     "2027-01-15")
    add_subscription(ledger, "Yearly Pro", "240", "USD", "yearly",
                     "2027-06-01")
    add_subscription(ledger, "Seoul AI Plan", "29000", "KRW", "monthly",
                     "2026-12-28")
    add_usage(ledger, "OpenAI API", "3.42", "USD", "2026-12-01")
    add_usage(ledger, "OpenAI API", "5.10", "USD", "2026-12-09")
    add_usage(ledger, "OpenAI API", "7.77", "USD", "2026-11-20")
    return ledger


class MoneyTests(unittest.TestCase):
    def test_yearly_amortized_over_twelve_months(self):
        sub = {"name": "Y", "price": "240", "currency": "USD",
               "cycle": "yearly"}
        self.assertEqual(monthly_equivalent(sub), Decimal("20"))

    def test_monthly_equivalent_is_price(self):
        sub = {"name": "M", "price": "20", "currency": "USD",
               "cycle": "monthly"}
        self.assertEqual(monthly_equivalent(sub), Decimal("20"))

    def test_decimal_totals_are_exact(self):
        ledger = empty_ledger()
        for _ in range(3):
            add_usage(ledger, "API", "0.10", "USD", "2026-12-01")
        report = build_report(ledger, "2026-12", "USD", {}, TODAY)
        self.assertEqual(report["usage_total_base"], Decimal("0.30"))

    def test_negative_amount_rejected(self):
        with self.assertRaises(ValueError):
            add_usage(empty_ledger(), "API", "-1", "USD", "2026-12-01")


class ReportTests(unittest.TestCase):
    def test_report_totals_with_rate(self):
        report = build_report(sample_ledger(), "2026-12", "USD",
                              {"KRW": Decimal("0.00072")}, TODAY)
        # subs: 20 + 240/12 + 29000*0.00072 = 20 + 20 + 20.88
        self.assertEqual(report["subscriptions_total_base"],
                         Decimal("60.88"))
        # usage in December only: 3.42 + 5.10
        self.assertEqual(report["usage_total_base"], Decimal("8.52"))
        self.assertEqual(report["grand_total_base"], Decimal("69.40"))
        self.assertEqual(report["warnings"], [])

    def test_unknown_currency_warns_and_is_excluded(self):
        report = build_report(sample_ledger(), "2026-12", "USD", {}, TODAY)
        self.assertEqual(report["subscriptions_total_base"], Decimal("40"))
        self.assertTrue(any("KRW" in w for w in report["warnings"]))
        krw = [s for s in report["subscriptions"]
               if s["currency"] == "KRW"][0]
        self.assertIsNone(krw["monthly_base"])

    def test_usage_filtered_to_month_and_grouped(self):
        report = build_report(sample_ledger(), "2026-12", "USD",
                              {"KRW": Decimal("0.00072")}, TODAY)
        self.assertEqual(len(report["usage"]), 1)
        bucket = report["usage"][0]
        self.assertEqual(bucket["entries"], 2)
        self.assertEqual(bucket["by_currency"]["USD"], Decimal("8.52"))

    def test_bad_month_rejected(self):
        with self.assertRaises(ValueError):
            build_report(sample_ledger(), "2026-13", "USD", {}, TODAY)

    def test_parse_rate(self):
        code, rate = parse_rate("KRW=0.00072")
        self.assertEqual(code, "KRW")
        self.assertEqual(rate, Decimal("0.00072"))
        with self.assertRaises(ValueError):
            parse_rate("KRW")


class RenewalTests(unittest.TestCase):
    def test_renewals_within_30_days(self):
        upcoming = renewals_within(sample_ledger(), TODAY, days=30)
        self.assertEqual([s["name"] for s in upcoming], ["Seoul AI Plan"])
        self.assertEqual(upcoming[0]["days_until"], 13)

    def test_past_renewal_excluded(self):
        ledger = empty_ledger()
        add_subscription(ledger, "Old", "10", "USD", "monthly", "2026-12-01")
        self.assertEqual(renewals_within(ledger, TODAY), [])


class LedgerFileTests(unittest.TestCase):
    def test_add_list_round_trip_in_temp_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "ledger.json")
            self.assertEqual(main(["--file", path, "add-sub", "ChatGPT Plus",
                                   "--price", "20", "--currency", "USD",
                                   "--cycle", "monthly",
                                   "--renews", "2027-01-15"]), 0)
            self.assertEqual(main(["add-usage", "OpenAI API",
                                   "--amount", "3.42", "--date", "2026-12-01",
                                   "--file", path]), 0)
            self.assertEqual(main(["--file", path, "list"]), 0)
            ledger = load_ledger(path)
            self.assertEqual(len(ledger["subscriptions"]), 1)
            self.assertEqual(len(ledger["usage"]), 1)
            self.assertEqual(ledger["usage"][0]["amount"], "3.42")

    def test_readding_subscription_replaces_it(self):
        ledger = empty_ledger()
        add_subscription(ledger, "Plus", "20", "USD", "monthly")
        add_subscription(ledger, "Plus", "25", "USD", "monthly")
        self.assertEqual(len(ledger["subscriptions"]), 1)
        self.assertEqual(ledger["subscriptions"][0]["price"], "25")

    def test_missing_file_loads_as_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = load_ledger(Path(tmp) / "nope.json")
            self.assertEqual(ledger, {"subscriptions": [], "usage": []})

    def test_save_and_load_preserves_amounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.json"
            save_ledger(path, sample_ledger())
            loaded = load_ledger(path)
            self.assertEqual(loaded["subscriptions"][2]["price"], "29000")


if __name__ == "__main__":
    unittest.main()
