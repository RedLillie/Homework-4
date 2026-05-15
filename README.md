# global-currency-converter — Week 5 AI Skill

**Video walkthrough:** https://youtu.be/l58vLtyfqqg

---

## What the skill does

`global-currency-converter` converts amounts between **166 world currencies** using live exchange rates. It uses two APIs in tandem: the European Central Bank (Frankfurter) for major currencies with historical date support, and Open Exchange Rates as an automatic fallback for broader global coverage.

Examples:
- "Convert 200 USD to EUR" → **170.91 EUR** (live rate)
- "What was 500 GBP in JPY on June 1, 2023?" → **86,951 JPY**
- "How much is 10,000 Nigerian Naira in Kenyan Shillings?" → uses fallback API
- "Convert 100 USD to FAKE" → clear error with instructions

---

## Why I chose it

A language model has no access to current exchange rates — they change every business day and cannot be recalled from training data. The script fetches live data from an external API, does the arithmetic precisely, and returns structured JSON the model narrates. Without the script, the model would have to guess or refuse. This makes the script genuinely load-bearing.

---

## How to use it

The skill lives at `.claude/skills/global-currency-converter/`. Claude Code picks it up when you ask about currency conversions.

**Run the script directly:**
```bash
# Live rate
python .claude/skills/global-currency-converter/scripts/convert.py 200 USD EUR --pretty

# Historical rate
python .claude/skills/global-currency-converter/scripts/convert.py 500 GBP JPY --date 2023-06-01 --pretty

# List all supported currency codes
python .claude/skills/global-currency-converter/scripts/convert.py --list --pretty
```

**In the agent**, ask naturally:
- "Convert 200 dollars to euros."
- "How much is 1000 JPY in USD?"
- "What was 500 GBP worth in Japanese yen on June 1, 2023?"

---

## What the script does

`scripts/convert.py`:

1. Accepts an amount, source currency, and target currency (plus an optional `--date` for historical lookups)
2. Tries **Frankfurter** first (ECB data, best quality, supports historical dates)
3. Automatically falls back to **Open Exchange Rates** if the currency isn't covered by Frankfurter — enabling 166 world currencies with no extra configuration
4. Returns structured JSON with the converted amount, exchange rate, date, and which API was used
5. Handles errors: unknown currency codes, network failures, and same-currency no-ops

---

## Folder structure

```
.claude/
└── skills/
    └── global-currency-converter/
        ├── SKILL.md
        ├── references/
        │   └── currency-codes.md
        └── scripts/
            └── convert.py
README.md
```

---

## Test cases demonstrated

| Case | Input | Result |
|---|---|---|
| Normal | 200 USD → EUR | 170.91 EUR (live ECB rate) |
| Edge | 500 GBP → JPY on 2023-06-01 | 86,951 JPY (historical rate) |
| Decline | 100 USD → FAKE | Error: unknown currency code; suggests `--list` |

---

## What worked well

- Live rate fetching makes the script genuinely necessary — the model cannot substitute for it
- Historical date support adds real utility for things like expense reports or financial retrospectives
- The `--list` flag surfaces all supported currencies directly, so unknown-code errors are self-correcting

## Limitations

- Rates update once per business day (ECB schedule); not real-time tick data
- No weekend rates — the API returns the most recent weekday rate
- Fiat currencies only — cryptocurrencies (BTC, ETH, etc.) are not supported
- Requires an internet connection; returns a clear error if offline
