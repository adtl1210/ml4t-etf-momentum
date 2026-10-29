"""M2-07: 21-session forward label that matches the backtest fill.

For a decision at the close of session t, the backtest buys at open(t+1). The label is therefore the
total return from open(t+1) to open(t+22), minus the cash return over the same 21 sessions:

    fwd_ret_21[t] = TRI_open[t+22] / TRI_open[t+1] - 1 - cash_rate[t] * 21 / 252

TRI_open compounds ret_oo, which adds dividends on their ex-date. cash_rate[t] is the T-bill yield known
at t. Rows whose window runs past the last development session are NaN, so no label ever touches 2024.
"""
import numpy as np
import pandas as pd

HORIZON = 21
SESSIONS_PER_YEAR = 252


def compute_labels(panel: pd.DataFrame, horizon: int = HORIZON) -> pd.DataFrame:
    """Return (date, symbol, fwd_ret_21, fwd_ret_21_raw, label_end) aligned to the panel rows."""
    ret_oo = panel.pivot(index="date", columns="symbol", values="ret_oo").sort_index()
    observed = ret_oo.notna()
    observed.iloc[0] = True
    tri_open = (1 + ret_oo.fillna(0.0)).cumprod().where(observed)

    raw = tri_open.shift(-(horizon + 1)) / tri_open.shift(-1) - 1
    cash = panel.groupby("date")["cash_rate"].first().reindex(raw.index)
    excess = raw.sub(cash * horizon / SESSIONS_PER_YEAR, axis=0)

    dates = raw.index
    end_idx = np.arange(len(dates)) + horizon + 1
    label_end = pd.Series(pd.NaT, index=dates, dtype="datetime64[ns]")
    ok = end_idx < len(dates)
    label_end.iloc[np.where(ok)[0]] = dates[end_idx[ok]]

    out = pd.concat({"fwd_ret_21": excess.stack(future_stack=True),
                     "fwd_ret_21_raw": raw.stack(future_stack=True)}, axis=1)
    out.index.names = ["date", "symbol"]
    out = out.reset_index()
    out["label_end"] = out["date"].map(label_end)
    return out.sort_values(["date", "symbol"], kind="stable").reset_index(drop=True)
