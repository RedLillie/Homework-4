---
name: global-currency-converter
description: Converts amounts between 166 world currencies using live exchange rates. Uses the European Central Bank (Frankfurter API) for major currencies with historical date support, and Open Exchange Rates as a fallback for broader global coverage. Use when the user asks to convert money between any two currencies, check today's exchange rate, or look up what an amount was worth on a past date.
---

# Currency Converter

Convert amounts between currencies using live or historical rates. The script fetches real-time data the model cannot know — current exchange rates — and handles the arithmetic precisely. Your job is to run the script and present the result clearly.

## When to use this skill

- The user asks to convert an amount from one currency to another (e.g., "convert 200 USD to EUR")
- The user asks for the current exchange rate between two currencies
- The user wants to know what an amount was worth on a specific past date (e.g., "what was 500 GBP in JPY on 2023-06-01?")
- The user asks "how much is X in Y?" where X and Y are currency names or codes

## When NOT to use this skill

- The user asks about cryptocurrency (BTC, ETH, etc.) — only fiat currencies are supported
- The user does not provide an amount or currencies — ask for the missing pieces before running
- The user asks for financial advice or predictions — this skill only reports rates, it does not forecast

## Expected inputs

Three things are needed:
1. A numeric amount
2. A source currency (3-letter ISO code, e.g. USD, EUR, GBP, JPY)
3. A target currency (3-letter ISO code)
4. Optional: a date in YYYY-MM-DD format for historical rates

If the user says "euros" or "dollars" instead of a code, infer the standard ISO code (EUR, USD). If ambiguous (e.g., "dollars" could be USD, CAD, AUD), ask which one.

## Step-by-step instructions

1. Extract the amount, source currency, and target currency from the user's message.
2. Convert currency names to ISO codes if needed.
3. Run the script:
   ```
   python .claude/skills/global-currency-converter/scripts/convert.py <amount> <FROM> <TO> --pretty
   ```
   With a historical date:
   ```
   python .claude/skills/global-currency-converter/scripts/convert.py <amount> <FROM> <TO> --date YYYY-MM-DD --pretty
   ```
   To list all supported currencies:
   ```
   python .claude/skills/global-currency-converter/scripts/convert.py --list --pretty
   ```
4. If the script returns an `error` key, report it and suggest a fix (e.g., unknown currency code → run `--list`).
5. Present the result as a short, clear sentence using `output.amount` and `rate_label`.

## Expected output format

One clear sentence. Example:

> 200 USD = **183.42 EUR** (rate: 1 USD = 0.9171 EUR, as of 2026-05-14)

For historical queries, note the date:

> On 2023-06-01, 500 GBP = **567.80 USD** (rate: 1 GBP = 1.1356 USD)

## Supported currencies

166 currencies across Africa, Americas, Asia, Europe, Middle East, and Oceania. See `references/currency-codes.md` for the full list, or run `python convert.py --list` to get the live merged list.

## Limitations

- Rates update once per business day (ECB/Open ER schedule) — not real-time tick data
- Historical rates (`--date`) only available for Frankfurter-supported currencies (~33 major ones); exotic currencies fall back to the latest available rate automatically
- Cryptocurrencies (BTC, ETH, etc.) are not supported
- Requires an internet connection; returns a clear error if offline
