"""M2: reconcile the 20-ETF candidate's distributions with issuer/exchange sources and collect payable dates.

Run from the repo root after the snapshot steps in experiments/final_20261202/README.md:
    python experiments/final_20261202/m2_distributions_20.py

Sources: State Street workbook (SPY, MDY, XL*), iShares fund download (IWM, IWD, IWF, IWB, IWN, IJH, IYR),
Nasdaq dividend API (QQQ, from 2012-06 only). No free machine-readable source was found for VTV and VUG.
Downloads are parsed in memory; only ex-dates before 2024-01-01 are kept and nothing raw is written.
Outputs (outputs/m2_final_20261201/m2_review/, not in Git): distributions_20.csv, pay_dates_20.csv, summary_20.json.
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

ROOT = Path(__file__).resolve().parents[2]
CAND = ROOT / "outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN/raw_development"
OUT = ROOT / "outputs/m2_final_20261201/m2_review"
FIRST, LAST, CUTOFF = pd.Timestamp("2006-01-03"), pd.Timestamp("2023-12-29"), pd.Timestamp("2024-01-01")
TOL = 0.001
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "*/*"}
SSGA = ["SPY", "MDY", "XLE", "XLK", "XLV", "XLI", "XLP", "XLU", "XLY", "XLB"]
# Portfolio ids checked by amount agreement with the vendor (IWN is 239712, Russell 2000 Value; 239714 is Russell 3000).
ISHARES = {"IWM": 239710, "IWD": 239708, "IWF": 239706, "IWB": 239707, "IWN": 239712, "IJH": 239763, "IYR": 239520}
NASDAQ = ["QQQ"]
NO_SOURCE = ["VTV", "VUG"]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def num(x):
    s = str(x or "").replace("$", "").replace(",", "").strip()
    return float(s) if s not in ("", "N/A", "--") else 0.0


def ssga(raw):
    ws = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h).strip() for h in rows[0]]
    df = pd.DataFrame([r for r in rows[1:] if r and str(r[1]).strip() in SSGA], columns=head)
    amt = df["DIVIDEND ($)"].map(num) + df["SHORT TERM CAPITAL GAIN ($)"].map(num) + df["LONG TERM CAPITAL GAIN ($)"].map(num)
    return pd.DataFrame({"symbol": df["TICKER"].str.strip(), "ex_date": df["EX-DATE"], "record_date": df["RECORD DATE"],
                         "payable_date": df["PAYABLE DATE"], "amount": amt, "source": "State Street workbook"})


def ishares(symbol, raw):
    text = raw.decode("utf-8", errors="replace")
    body = re.search(r'<ss:Worksheet ss:Name="Distributions">(.*?)</ss:Worksheet>', text, re.S).group(1)
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<ss:Cell[^>]*>(.*?)</ss:Cell>", r, re.S)]
            for r in re.findall(r"<ss:Row[^>]*>(.*?)</ss:Row>", body, re.S)]
    df = pd.DataFrame([r for r in rows[1:] if len(r) == len(rows[0])], columns=rows[0])
    return pd.DataFrame({"symbol": symbol, "ex_date": df["Ex-Date"], "record_date": df["Record Date"],
                         "payable_date": df["Payable Date"], "amount": df["Total Distribution"].map(num),
                         "source": "iShares fund download"})


def nasdaq(symbol, raw):
    df = pd.DataFrame(json.loads(raw)["data"]["dividends"]["rows"])
    return pd.DataFrame({"symbol": symbol, "ex_date": df["exOrEffDate"], "record_date": df["recordDate"],
                         "payable_date": df["paymentDate"], "amount": df["amount"].map(num), "source": "Nasdaq dividend API"})


def keep(df):
    for c in ("ex_date", "record_date", "payable_date"):
        df[c] = pd.to_datetime(df[c], errors="coerce", format="mixed")
    return df[df["ex_date"] < CUTOFF].astype({"ex_date": "datetime64[ns]"})


def vendor(symbol):
    raw = pd.read_csv(CAND / f"{symbol}_2006_2023.csv", parse_dates=["date"])
    amt = raw["Dividends"].fillna(0) + raw.get("Capital Gains", 0)
    ev = pd.DataFrame({"symbol": symbol, "ex_date": raw["date"], "vendor_amount": amt})
    ev = ev[ev["vendor_amount"] != 0].copy()
    ev["ex_date"] = ev["ex_date"].astype("datetime64[ns]")
    return ev


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sources, frames = [], []
    raw = get("https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx")
    frames.append(keep(ssga(raw)))
    sources.append({"source": "State Street workbook", "symbols": SSGA, "sha256": hashlib.sha256(raw).hexdigest()})
    for s, pid in ISHARES.items():
        raw = get("https://www.blackrock.com/varnish-api/blk-one01-product-data/product-data/api/v1/get-fund-document"
                  f"?appType=PRODUCT_PAGE&appSubType=ISHARES&targetSite=us-ishares&locale=en_US&portfolioId={pid}"
                  "&component=fundDownload&userType=individual")
        frames.append(keep(ishares(s, raw)))
        sources.append({"source": "iShares fund download", "symbols": [s], "portfolio_id": pid, "sha256": hashlib.sha256(raw).hexdigest()})
    for s in NASDAQ:
        raw = get(f"https://api.nasdaq.com/api/quote/{s}/dividends?assetclass=etf")
        frames.append(keep(nasdaq(s, raw)))
        sources.append({"source": "Nasdaq dividend API", "symbols": [s], "sha256": hashlib.sha256(raw).hexdigest()})
    src = pd.concat(frames, ignore_index=True)

    rec, summary = [], []
    symbols = sorted(p.name.split("_")[0] for p in CAND.glob("*_2006_2023.csv"))
    for s in symbols:
        v = vendor(s)
        o = src[(src["symbol"] == s) & src["ex_date"].between(FIRST, LAST)].groupby("ex_date", as_index=False).agg(
            amount=("amount", "sum"), record_date=("record_date", "first"), payable_date=("payable_date", "first"), source=("source", "first"))
        # Yahoo back-adjusts history for later splits. If issuer per-share amounts are a near-integer multiple of the
        # vendor's on matched dates, record that unit factor (an inference, not an issuer notice) and compare in vendor units.
        both = v.merge(o, on="ex_date")
        ratio = float((both["amount"] / both["vendor_amount"]).median()) if len(both) else 1.0
        factor = round(ratio) if round(ratio) >= 2 and abs(ratio - round(ratio)) < 0.01 else 1
        o = o.assign(issuer_amount=o["amount"], amount=o["amount"] / factor)
        m = v.merge(o, on="ex_date", how="outer", indicator=True)
        m["symbol"] = s
        m["unit_factor_inferred"] = factor
        start = o["ex_date"].min() if len(o) else pd.NaT
        def status(r):
            if r["_merge"] == "both":
                return "match" if abs(r["vendor_amount"] - r["amount"]) <= TOL else "amount_differs"
            if r["_merge"] == "left_only":
                return "no_source" if pd.isna(start) or r["ex_date"] < start else "vendor_only"
            return "source_only"
        m["status"] = m.apply(status, axis=1)
        rec.append(m.drop(columns="_merge"))
        c = m["status"].value_counts().to_dict()
        lag = (m["payable_date"] - m["ex_date"]).dt.days
        summary.append({"symbol": s, "vendor_events": len(v), "source": o["source"].iloc[0] if len(o) else "none",
                        "source_from": None if pd.isna(start) else str(start.date()), "unit_factor_inferred": factor,
                        **{k: int(c.get(k, 0)) for k in ["match", "amount_differs", "vendor_only", "source_only", "no_source"]},
                        "payable_before_ex": int((lag < 0).sum()), "pay_lag_median_days": None if lag.dropna().empty else float(lag.median())})
    rec = pd.concat(rec, ignore_index=True)
    rec.to_csv(OUT / "distributions_20.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
    pay = rec[rec["status"] == "match"][["symbol", "ex_date", "vendor_amount", "issuer_amount", "unit_factor_inferred",
                                         "record_date", "payable_date", "source"]]
    pay.to_csv(OUT / "pay_dates_20.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
    sm = pd.DataFrame(summary)
    totals = {"vendor_events": int(sm.vendor_events.sum()), "matched_with_payable_date": int(sm.match.sum()),
              "amount_differs": int(sm.amount_differs.sum()), "vendor_only": int(sm.vendor_only.sum()),
              "source_only": int(sm.source_only.sum()), "no_source": int(sm.no_source.sum())}
    (OUT / "summary_20.json").write_text(json.dumps({"retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tolerance_usd": TOL, "period": [str(FIRST.date()), str(LAST.date())], "sources": sources, "no_free_source": NO_SOURCE,
        "totals": totals, "symbols": summary, "holdout_evaluations": 0}, indent=2) + "\n")
    print(sm.to_string(index=False)); print(totals)


if __name__ == "__main__":
    main()
