#!/usr/bin/env python3
"""
Currency Converter — fetch live or historical exchange rates and convert amounts.

Primary API:  Frankfurter (api.frankfurter.app) — ECB data, ~33 major currencies,
              supports historical rates by date.
Fallback API: Open Exchange Rates (open.er-api.com) — ~166 world currencies,
              live rates only (no historical on free tier).

Usage:
    python convert.py <amount> <from> <to> [to2] [to3] ...
    python convert.py 100 USD EUR
    python convert.py 400 JPY USD CAD CHF
    python convert.py 50 GBP JPY --date 2024-01-15
    python convert.py --list
"""

import sys
import json
import ssl
import argparse
import urllib.request
import urllib.error
from datetime import date


FRANKFURTER_URL = "https://api.frankfurter.app"
OPEN_ER_URL = "https://open.er-api.com/v6/latest"


def _ssl_context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    ctx = ssl.create_default_context()
    if sys.platform == "darwin":
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx


def fetch(url: str) -> dict:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "currency-converter-skill/1.0"})
        with urllib.request.urlopen(req, timeout=8, context=_ssl_context()) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            msg = json.loads(body).get("message", body)
        except Exception:
            msg = body
        return {"_http_error": e.code, "message": msg}
    except urllib.error.URLError as e:
        return {"_network_error": str(e.reason)}
    except Exception as e:
        return {"_error": str(e)}


def _network_error(data: dict) -> str | None:
    if "_network_error" in data:
        return f"Network error: {data['_network_error']}"
    if "_error" in data:
        return data["_error"]
    return None


def _is_not_found(data: dict) -> bool:
    if data.get("_http_error") == 404:
        return True
    msg = data.get("message", "").lower()
    return "not found" in msg or "not supported" in msg


def convert_frankfurter(amount: float, from_cur: str, to_cur: str, on_date: str | None) -> dict:
    endpoint = on_date if on_date else "latest"
    url = f"{FRANKFURTER_URL}/{endpoint}?amount={amount}&from={from_cur}&to={to_cur}"
    data = fetch(url)

    err = _network_error(data)
    if err:
        return {"_net_error": err}

    if "_http_error" in data:
        if _is_not_found(data):
            return {"_not_found": True}
        # Fall back on any server-side or gateway error
        if data["_http_error"] >= 500:
            return {"_not_found": True}
        return {"error": f"Frankfurter API error {data['_http_error']}: {data.get('message', '')}"}

    converted = data.get("rates", {}).get(to_cur)
    if converted is None:
        return {"_not_found": True}

    rate = round(converted / amount, 6)
    return {
        "input": {"amount": amount, "currency": from_cur},
        "output": {"amount": round(converted, 4), "currency": to_cur},
        "output_rounded": round(converted, 2),
        "rate": rate,
        "rate_label": f"1 {from_cur} = {rate} {to_cur}",
        "date": data.get("date"),
        "source": "European Central Bank via Frankfurter API",
    }


def _parse_open_er_date(data: dict) -> str:
    ts = data.get("time_last_update_unix")
    if ts:
        from datetime import datetime, timezone
        return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
    return str(date.today())


def convert_open_er(amount: float, from_cur: str, to_cur: str) -> dict:
    url = f"{OPEN_ER_URL}/{from_cur}"
    data = fetch(url)

    err = _network_error(data)
    if err:
        return {"error": err}

    if data.get("result") != "success":
        if _is_not_found(data) or data.get("_http_error") == 404:
            return {"error": f"Currency '{from_cur}' is not supported by either API."}
        return {"error": f"Open ER API error: {data.get('error-type', data)}"}

    rate_to_usd = data.get("rates", {})
    if to_cur not in rate_to_usd:
        return {"error": f"Currency '{to_cur}' is not supported by either API."}

    # Convert: from_cur → USD → to_cur
    rate = round(rate_to_usd[to_cur], 6)
    converted = round(amount * rate, 4)

    return {
        "input": {"amount": amount, "currency": from_cur},
        "output": {"amount": converted, "currency": to_cur},
        "output_rounded": round(converted, 2),
        "rate": rate,
        "rate_label": f"1 {from_cur} = {rate} {to_cur}",
        "date": _parse_open_er_date(data),
        "source": "Open Exchange Rates (open.er-api.com)",
        "note": "Historical rates not available for this currency pair; showing latest rate.",
    }


def convert(amount: float, from_cur: str, to_cur: str, on_date: str | None) -> dict:
    from_cur = from_cur.upper().strip()
    to_cur = to_cur.upper().strip()

    if from_cur == to_cur:
        return {
            "input": {"amount": amount, "currency": from_cur},
            "output": {"amount": amount, "currency": to_cur},
            "output_rounded": amount,
            "rate": 1.0,
            "rate_label": f"1 {from_cur} = 1 {to_cur}",
            "date": on_date or str(date.today()),
            "note": "Same currency — no conversion needed.",
        }

    result = convert_frankfurter(amount, from_cur, to_cur, on_date)

    # Fall back to open.er-api.com if Frankfurter doesn't know the currency
    if "_not_found" in result or "_net_error" in result:
        if on_date:
            result = convert_open_er(amount, from_cur, to_cur)
            if "error" not in result:
                result["note"] = (
                    f"Historical rates not available for this currency pair via Frankfurter. "
                    f"Showing latest rate from Open Exchange Rates instead."
                )
        else:
            result = convert_open_er(amount, from_cur, to_cur)

    return result


def list_currencies() -> dict:
    # Merge both APIs' supported currencies
    frank_data = fetch(f"{FRANKFURTER_URL}/currencies")
    frank_err = _network_error(frank_data)
    frank_currencies = {} if frank_err else frank_data

    open_er_data = fetch(f"{OPEN_ER_URL}/USD")
    open_er_err = _network_error(open_er_data)
    open_er_currencies = (
        {k: k for k in open_er_data.get("rates", {})}
        if not open_er_err and open_er_data.get("result") == "success"
        else {}
    )

    if frank_err and open_er_err:
        return {"error": "Could not reach either currency API. Check your network connection."}

    merged = {**open_er_currencies, **frank_currencies}
    return {
        "total_supported": len(merged),
        "currencies": dict(sorted(merged.items())),
        "sources": {
            "frankfurter": "ECB rates, historical support" if not frank_err else "unavailable",
            "open_er": f"{len(open_er_currencies)} currencies, live only" if not open_er_err else "unavailable",
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Convert currencies using live rates.")
    parser.add_argument("amount", nargs="?", type=float)
    parser.add_argument("from_currency", nargs="?")
    parser.add_argument("to_currencies", nargs="*", help="One or more target currency codes")
    parser.add_argument("--date", "-d", help="Historical date YYYY-MM-DD (Frankfurter currencies only)")
    parser.add_argument("--list", action="store_true", help="List all supported currencies")
    parser.add_argument("--predict", action="store_true", help="(Always fails) Demonstrate that predictions are not supported")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()

    indent = 2 if args.pretty else None

    if args.list:
        print(json.dumps(list_currencies(), indent=indent))
        return

    if getattr(args, "predict", False):
        result = {
            "error": "Prediction not supported.",
            "reason": (
                "This skill only reports live and historical exchange rates from the "
                "European Central Bank and Open Exchange Rates. Exchange rates are affected "
                "by inflation, interest rate decisions, geopolitical events, and market sentiment "
                "— none of which can be reliably forecast by a deterministic script or a language model."
            ),
            "suggestion": "Use --date YYYY-MM-DD to look up a past rate instead.",
        }
        print(json.dumps(result, indent=indent))
        sys.exit(1)
        return

    if args.amount is None or args.from_currency is None or not args.to_currencies:
        print(json.dumps({"error": "Usage: convert.py <amount> <from> <to> [to2 to3 ...] [--date YYYY-MM-DD]"}))
        sys.exit(1)

    if len(args.to_currencies) == 1:
        result = convert(args.amount, args.from_currency, args.to_currencies[0], args.date)
        print(json.dumps(result, indent=indent))
        if "error" in result:
            sys.exit(1)
    else:
        results = []
        has_error = False
        for to_cur in args.to_currencies:
            r = convert(args.amount, args.from_currency, to_cur, args.date)
            results.append(r)
            if "error" in r:
                has_error = True
        print(json.dumps(results, indent=indent))
        if has_error:
            sys.exit(1)


if __name__ == "__main__":
    main()
