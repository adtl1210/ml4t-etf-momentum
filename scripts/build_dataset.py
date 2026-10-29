"""M2-02: raw development CSVs -> one long daily panel.

Run from the repo root:
    python scripts/build_dataset.py

Output: data/processed/panel.parquet with one row per (NYSE session, symbol).

Rules
- Prices are the vendor's raw (split-adjusted, NOT dividend-adjusted) OHLC. Adj Close is dropped: Yahoo
  back-adjusts it with dividends paid after 2023, i.e. holdout-era information.
- Total returns add the cash distribution on its ex-date:
      ret_oo[t] = (open[t]  + dist[t]) / open[t-1]  - 1     (open -> open, used by labels/backtest)
      ret_cc[t] = (close[t] + dist[t]) / close[t-1] - 1     (close -> close, used by features)
  where dist = Dividends + Capital Gains with ex-date t. Each step only uses data known at t.
- Rows are aligned to the NYSE calendar. A session with no vendor row stays in the panel with
  is_missing = True and NaN prices; nothing is forward-filled.
"""
from pathlib import Path
import hashlib

import exchange_calendars as xcals
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "development"
OUT = ROOT / "data" / "processed" / "panel.parquet"

SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]
FIRST_SESSION, LAST_SESSION = "2006-01-03", "2023-12-29"
HOLDOUT_START = pd.Timestamp("2024-01-01")


def load_raw(symbol: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / f"{symbol}_2006_2023.csv", index_col=0)
    df.index = pd.to_datetime(df.index, utc=True).tz_convert("America/New_York").tz_localize(None).normalize()
    if df.index.max() >= HOLDOUT_START:
        raise SystemExit(f"{symbol}: raw file contains holdout dates")
    if df.index.duplicated().any():
        raise SystemExit(f"{symbol}: duplicate dates in raw file")
    if df["Stock Splits"].ne(0).any():
        # yfinance OHLC is already split-adjusted; a split here would need a manual check.
        raise SystemExit(f"{symbol}: split event found, review before building the panel")
    return df.sort_index()


def build_symbol(symbol: str, sessions: pd.DatetimeIndex) -> pd.DataFrame:
    raw = load_raw(symbol)
    df = raw.reindex(sessions)
    out = pd.DataFrame(index=sessions)
    out["symbol"] = symbol
    out["is_missing"] = df["Close"].isna()
    out["open"], out["high"], out["low"], out["close"] = df["Open"], df["High"], df["Low"], df["Close"]
    out["volume"] = df["Volume"]
    out["dividend"] = df["Dividends"].fillna(0.0)
    out["capital_gain"] = df["Capital Gains"].fillna(0.0) if "Capital Gains" in df else 0.0
    dist = out["dividend"] + out["capital_gain"]

    # fill_method=None semantics: a missing session gives NaN returns on both sides, never a stitched return
    out["ret_oo"] = (out["open"] + dist) / out["open"].shift(1) - 1
    out["ret_cc"] = (out["close"] + dist) / out["close"].shift(1) - 1
    out["dollar_volume"] = out["close"] * out["volume"]
    out["extra_vendor_rows"] = len(raw.index.difference(sessions))
    return out


def main() -> None:
    nyse = xcals.get_calendar("XNYS", start="2005-01-01")
    sessions = pd.DatetimeIndex(nyse.sessions_in_range(FIRST_SESSION, LAST_SESSION)).tz_localize(None)
    sessions.name = "date"

    panel = pd.concat([build_symbol(s, sessions) for s in SYMBOLS]).reset_index()
    # Cash earns 0 under the agreed setup (M1 contract): the publication time of a T-bill series
    # has not been verified, so no cash rate is used. Kept as a column so labels/backtest stay explicit.
    panel["cash_rate"] = 0.0
    panel = panel.sort_values(["date", "symbol"], kind="stable").reset_index(drop=True)

    assert panel["date"].max() < HOLDOUT_START
    assert not panel.duplicated(["date", "symbol"]).any()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(OUT, index=False)

    content_hash = hashlib.sha256(
        pd.util.hash_pandas_object(panel, index=False).values.tobytes()
    ).hexdigest()
    summary = panel.groupby("symbol").agg(
        rows=("date", "size"), missing_sessions=("is_missing", "sum"),
        extra_vendor_rows=("extra_vendor_rows", "first"), dividend_days=("dividend", lambda x: int(x.ne(0).sum())),
    )
    print(summary.to_string())
    print(f"NYSE sessions: {len(sessions)} | panel rows: {len(panel)} | content sha256: {content_hash[:16]}")
    print("Wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
