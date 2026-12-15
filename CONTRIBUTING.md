# Contributing

Thanks for helping people see what their AI stack really costs.

```bash
git clone https://github.com/Jacksonx01/ai-bill.git
cd ai-bill
pip install -e .
python -m unittest discover -s tests -v
```

Ground rules:

- Standard library only — zero dependencies is a feature. Python 3.9+ must
  keep working.
- Local-first and private: no network calls, no telemetry, no uploading
  ledger data, ever.
- Never invent exchange rates or prices. Conversions use only rates the
  user supplies; missing rates warn and exclude.
- Money math stays in `Decimal`; every behavior change needs a test.
- Update `CHANGELOG.md` under "Unreleased" and both READMEs when behavior
  changes.
