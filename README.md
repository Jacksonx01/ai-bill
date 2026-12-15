# ai-bill

**A local ledger for your AI subscriptions and API spend. See what all those
plans and prepaid credits actually cost you per month, in one currency, with
renewal reminders — stored in a single JSON file on your own machine.**

**AI 订阅与 API 花费的本地账本。把一堆套餐和预付额度到底每月花多少钱，
换算成一种货币算清楚，还提醒你哪个快到期——数据只存在你自己电脑上的
一个 JSON 文件里，不上传任何东西。**

[中文说明](README.zh-CN.md) · [English](#quick-start)

Gemini Ultra here, ChatGPT Plus there, a Grok plan, Cursor prepaid credits,
API usage on top — nobody can answer "what do I spend on AI per month?"
from memory. ai-bill keeps a small local ledger of subscriptions and usage
charges and turns it into a monthly report: monthly-equivalent cost per
plan (yearly plans amortized over 12 months), API usage per provider, a
grand total in your base currency, and renewals coming up in 30 days.

- Zero dependencies. Python 3.9+, standard library only.
- Local-first: one JSON file (`~/.ai-bill.json` by default). No accounts,
  no sync, no telemetry, nothing uploaded.
- Honest money math: `Decimal` arithmetic, and currency conversion only
  with rates **you** supply. No rate for a currency? It warns and excludes
  that amount from totals instead of inventing an exchange rate.

## Quick start

```bash
pip install ai-bill           # once published to PyPI
# or from source:
git clone https://github.com/Jacksonx01/ai-bill.git
cd ai-bill && pip install -e .
```

```bash
ai-bill add-sub "ChatGPT Plus" --price 20 --currency USD --cycle monthly --renews 2027-01-15
ai-bill add-sub "Seoul AI Plan" --price 29000 --currency KRW --cycle monthly --renews 2026-12-28
ai-bill add-usage "OpenAI API" --amount 3.42 --currency USD --date 2026-12-01 --note embeddings
ai-bill report --month 2026-12 --base USD --rate KRW=0.00072
ai-bill list
```

`--rate KRW=0.00072` means 1 KRW = 0.00072 USD (your base currency). Repeat
`--rate` for each extra currency. `--file PATH` uses a different ledger file
(handy for trying the bundled example without touching your real data):

```bash
ai-bill --file examples/ledger.json report --month 2026-12 --base USD --rate KRW=0.00072 --today 2026-12-15
```

```text
AI bill report for 2026-12 (base: USD)

Subscriptions (monthly equivalent):
  ChatGPT Plus: 20.00 USD/month = 20.00 USD
  Example Yearly Pro: 20.00 USD/month = 20.00 USD
  Seoul AI Plan: 29,000.00 KRW/month = 20.88 USD
  Subscriptions total: 60.88 USD

API / usage in 2026-12:
  Cursor prepaid: 10.00 USD (1 entry) = 10.00 USD
  OpenAI API: 8.52 USD (2 entries) = 8.52 USD
  Usage total: 18.52 USD

Grand total: 79.40 USD

Renewals in the next 30 days:
  2026-12-28 (13d)  Seoul AI Plan: 29000 KRW
```

## Commands

| Command | What it does |
|---------|--------------|
| `ai-bill add-sub NAME --price N [--currency USD] [--cycle monthly\|yearly] [--renews YYYY-MM-DD]` | Add or update a subscription (same name replaces) |
| `ai-bill add-usage NAME --amount N [--currency USD] [--date YYYY-MM-DD] [--note TEXT]` | Record an API/usage charge (date defaults to today) |
| `ai-bill report [--month YYYY-MM] [--base USD] [--rate CODE=RATE ...]` | Monthly report with totals and upcoming renewals |
| `ai-bill list` | Show subscriptions and the 10 most recent usage entries |

Global: `--file PATH` before or after the subcommand selects the ledger file.

## Library use

```python
from decimal import Decimal
from ai_bill import load_ledger, build_report

report = build_report(load_ledger("~/.ai-bill.json"), month="2026-12",
                      base="USD", rates={"KRW": Decimal("0.00072")})
print(report["grand_total_base"], report["warnings"])
```

## Limits, plainly

- You enter the numbers yourself; ai-bill does not connect to provider
  billing APIs or read your email receipts.
- Exchange rates are whatever you pass in — stale rates give stale totals.
- It is a personal ledger, not accounting software: no taxes, no invoices,
  no double-entry bookkeeping.

## Contributing

Issues and pull requests welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).
