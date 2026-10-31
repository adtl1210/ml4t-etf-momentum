"""Fetch independent distribution histories (ex-date, record, payable, amount) for the development period.

Run from the repo root:  python scripts/fetch_issuer_distributions.py

Sources (independent of Yahoo):
  SPY      State Street SPDR historical distributions workbook (issuer)
  IEF, TLT iShares fund "Data Download" workbook, Distributions sheet (issuer)
  QQQ      Nasdaq dividend API (listing exchange; covers 2012 onwards only). Invesco's site exposes no
           machine-readable history for QQQ, so 2006-2011 stays unreconciled and is reported as such.
  GLD      pays no distributions; nothing to fetch.

Holdout hygiene: the downloaded files also contain 2024+ data (and the iShares file has NAV history).
Only rows with ex-date < 2024-01-01 are kept; the raw downloads are hashed, recorded and deleted.
Output: results/data_quality/distributions/source_<SYMBOL>.csv and sources.json.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import html
import io
import json
import re
import urllib.request

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "data_quality" / "distributions"
CUTOFF = pd.Timestamp("2024-01-01")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "*/*"}
COLUMNS = ["symbol", "ex_date", "record_date", "payable_date", "amount", "income", "cap_gains", "source"]

SSGA_URL = "https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx"
ISHARES_URL = ("https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document"
               "?appType=PRODUCT_PAGE&appSubType=ISHARES&targetSite=us-ishares&locale=en_US&portfolioId={pid}"
               "&component=fundDownload&userType=individual")
ISHARES_IDS = {"TLT": 239454, "IEF": 239456}
NASDAQ_URL = "https://api.nasdaq.com/api/quote/QQQ/dividends?assetclass=etf"


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def num(x) -> float:
    s = str(x or "").replace("$", "").replace(",", "").strip()
    return float(s) if s not in ("", "N/A", "--") else 0.0


def keep_development(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    df = df.copy()
    for c in ("ex_date", "record_date", "payable_date"):
        df[c] = pd.to_datetime(df[c], errors="coerce", format="mixed")
    kept = df[df["ex_date"] < CUTOFF].sort_values("ex_date").reset_index(drop=True)
    return kept[COLUMNS], int((df["ex_date"] >= CUTOFF).sum())


def spdr(raw: bytes) -> pd.DataFrame:
    ws = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h).strip() for h in rows[0]]
    df = pd.DataFrame([r for r in rows[1:] if r and str(r[1]).strip() == "SPY"], columns=head)
    cg = df["SHORT TERM CAPITAL GAIN ($)"].map(num) + df["LONG TERM CAPITAL GAIN ($)"].map(num)
    inc = df["DIVIDEND ($)"].map(num)
    return pd.DataFrame({"symbol": "SPY", "ex_date": df["EX-DATE"], "record_date": df["RECORD DATE"],
                         "payable_date": df["PAYABLE DATE"], "amount": inc + cg, "income": inc,
                         "cap_gains": cg, "source": "SSGA workbook"})


def ishares(symbol: str, raw: bytes) -> pd.DataFrame:
    text = raw.decode("utf-8", errors="replace")
    body = re.search(r'<ss:Worksheet ss:Name="Distributions">(.*?)</ss:Worksheet>', text, re.S).group(1)
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
             for c in re.findall(r"<ss:Cell[^>]*>(.*?)</ss:Cell>", r, re.S)]
            for r in re.findall(r"<ss:Row[^>]*>(.*?)</ss:Row>", body, re.S)]
    df = pd.DataFrame([r for r in rows[1:] if len(r) == len(rows[0])], columns=rows[0])
    cg = df["ST Cap Gains"].map(num) + df["LT Cap Gains"].map(num)
    return pd.DataFrame({"symbol": symbol, "ex_date": df["Ex-Date"], "record_date": df["Record Date"],
                         "payable_date": df["Payable Date"], "amount": df["Total Distribution"].map(num),
                         "income": df["Income"].map(num), "cap_gains": cg, "source": "iShares fund download"})


def nasdaq_qqq(raw: bytes) -> pd.DataFrame:
    rows = json.loads(raw)["data"]["dividends"]["rows"]
    df = pd.DataFrame(rows)
    amt = df["amount"].map(num)
    return pd.DataFrame({"symbol": "QQQ", "ex_date": df["exOrEffDate"], "record_date": df["recordDate"],
                         "payable_date": df["paymentDate"], "amount": amt, "income": amt, "cap_gains": 0.0,
                         "source": "Nasdaq dividend API"})


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [("SPY", SSGA_URL, spdr)] + \
           [(s, ISHARES_URL.format(pid=p), lambda raw, s=s: ishares(s, raw)) for s, p in ISHARES_IDS.items()] + \
           [("QQQ", NASDAQ_URL, nasdaq_qqq)]
    record = {"retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "cutoff_ex_date_exclusive": str(CUTOFF.date()), "raw_files_deleted_after_extraction": True,
              "sources": []}
    for symbol, url, parse in jobs:
        raw = get(url)  # kept in memory only; never written to disk
        df, dropped = keep_development(parse(raw))
        df.to_csv(OUT / f"source_{symbol}.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
        record["sources"].append({
            "symbol": symbol, "url": url, "raw_sha256": hashlib.sha256(raw).hexdigest(), "raw_bytes": len(raw),
            "rows_kept_ex_before_2024": len(df), "rows_dropped_ex_2024_or_later": dropped,
            "first_ex_date": str(df["ex_date"].min().date()), "last_ex_date": str(df["ex_date"].max().date())})
        print(f"{symbol}: kept {len(df)} rows {df['ex_date'].min().date()} -> {df['ex_date'].max().date()}")
    record["sources"].append({"symbol": "GLD", "note": "GLD pays no distributions (grantor trust holding gold)"})
    (OUT / "sources.json").write_text(json.dumps(record, indent=2) + "\n")
    print("Wrote", (OUT / "sources.json").relative_to(ROOT))


if __name__ == "__main__":
    main()
