"""Publish the latest completed US daily bars for analysis in ChatGPT."""
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import exchange_calendars as calendars
import pandas as pd

from rsi import wilder_rsi

NY = ZoneInfo("America/New_York")


def session_date(now, scheduled):
    calendar = calendars.get_calendar("XNYS")
    day = now.astimezone(NY).date()
    if scheduled and not calendar.is_session(day):
        return None
    session = calendar.date_to_session(day, direction="previous")
    if calendar.session_close(session) > now:
        session = calendar.previous_session(session)
    return session.date()


def snapshot(chart, symbol, expected):
    meta = chart["meta"]
    if meta["symbol"].upper() != symbol or meta["exchangeTimezoneName"] != NY.key:
        raise ValueError(f"{symbol}: unexpected instrument or market")
    bars = pd.DataFrame(chart["indicators"]["quote"][0],
                        index=pd.to_datetime(chart["timestamp"], unit="s", utc=True).tz_convert(NY).date)
    bars = bars.loc[bars.index <= expected, ["open", "high", "low", "close", "volume"]].dropna().sort_index()
    bars = bars.loc[~bars.index.duplicated(keep="first")]
    latest = bars.index[-1] if len(bars) else None
    if len(bars) < 60 or latest != expected:
        raise ValueError(f"{symbol}: {len(bars)} daily bars; latest {latest}, expected {expected}")
    close = bars.close
    macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    signal = macd.ewm(span=9, adjust=False).mean()
    recent = bars.tail(20).rename_axis("date").reset_index()
    recent["date"] = recent.date.map(str)
    return {"symbol": symbol, "currency": meta["currency"], "session": str(expected),
            "daily_bars": recent.to_dict("records"), "ma5": close.tail(5).mean(),
            "ma20": close.tail(20).mean(), "ma60": close.tail(60).mean(),
            "macd": macd.iloc[-1], "macd_signal": signal.iloc[-1],
            "macd_histogram": (macd - signal).iloc[-1], "rsi14": wilder_rsi(close, 14).iloc[-1]}


def collect(symbol, expected):
    end = int(datetime.combine(expected + timedelta(days=1), datetime.min.time(), NY).timestamp())
    start = end - 366 * 86400
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol, safe='')}?interval=1d&period1={start}&period2={end}"
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
                chart = json.load(response)["chart"]
            if chart["error"] or not chart["result"]:
                raise ValueError(f"{symbol}: missing Yahoo Finance response")
            return snapshot(chart["result"][0], symbol, expected)
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))


def main():
    now = datetime.now(timezone.utc)
    expected = session_date(now, os.getenv("GITHUB_EVENT_NAME") == "schedule")
    if expected is None:
        print("US market holiday; skipping.")
        return
    symbols = Path("watchlist.txt").read_text().split()
    if not symbols:
        raise ValueError("Empty watchlist")
    report = {"source": "Yahoo Finance", "price_basis": "daily OHLC, no dividend adjustment",
              "collected_utc": now.isoformat(), "stocks": [collect(s.upper(), expected) for s in symbols]}
    output = Path("data/latest.json")
    output.parent.mkdir(exist_ok=True)
    staging = output.with_suffix(".tmp")
    staging.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    staging.replace(output)


if __name__ == "__main__":
    main()
