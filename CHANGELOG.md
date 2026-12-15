# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-15

### Added

- `ai-bill add-sub`: record subscriptions (monthly/yearly, any currency,
  optional renewal date); re-adding a name updates it.
- `ai-bill add-usage`: record API/usage charges with date and note.
- `ai-bill report`: monthly-equivalent subscription cost (yearly amortized
  over 12 months), per-provider usage for a month, grand total in a base
  currency using only user-supplied `--rate` conversions (unknown currencies
  warn and are excluded), and renewals due within 30 days.
- `ai-bill list`: subscriptions and recent usage.
- Local JSON ledger (`~/.ai-bill.json` default, `--file` override),
  `Decimal` money math, zero dependencies, English/Chinese READMEs,
  example ledger, and a unittest suite.
