"""M2-05: signal-evaluation metrics shared by triage (notebook 04) and model comparison (notebook 05).

IC = Spearman rank correlation between a signal and the realised label across the 5 ETFs on one date.
With N = 5 a single date's IC can only take a few values and is very noisy, so inference is always done
on the time series of ICs, with Newey-West (HAC) standard errors because 21-day labels overlap:
consecutive daily ICs share ~20 of 21 return days. Use lag >= 21 for daily ICs.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats


def ic_by_date(df: pd.DataFrame, signal: str, label: str, date: str = "date", min_names: int = 3) -> pd.Series:
    """Cross-sectional Spearman IC per date. Dates with fewer than min_names valid pairs give NaN."""
    def one(g: pd.DataFrame) -> float:
        g = g[[signal, label]].dropna()
        if len(g) < min_names or g[signal].nunique() < 2 or g[label].nunique() < 2:
            return np.nan
        return stats.spearmanr(g[signal], g[label]).statistic

    return df.groupby(date)[[signal, label]].apply(one).rename(f"ic_{signal}")


def newey_west_mean(x: pd.Series, lag: int = 21, alpha: float = 0.05) -> dict:
    """Mean of x with a Newey-West (Bartlett kernel) standard error and a two-sided normal CI."""
    x = pd.Series(x).dropna()
    n = len(x)
    if n < 2:
        return {"n": n, "mean": np.nan, "se_nw": np.nan, "t_nw": np.nan, "p_nw": np.nan,
                "ci_low": np.nan, "ci_high": np.nan}
    fit = sm.OLS(x.to_numpy(), np.ones(n)).fit(cov_type="HAC", cov_kwds={"maxlags": min(lag, n - 1)})
    mean, se = float(fit.params[0]), float(fit.bse[0])
    z = stats.norm.ppf(1 - alpha / 2)
    t = mean / se if se > 0 else np.nan
    return {"n": n, "mean": mean, "se_nw": se, "t_nw": t,
            "p_nw": float(2 * stats.norm.sf(abs(t))) if se > 0 else np.nan,
            "ci_low": mean - z * se, "ci_high": mean + z * se}


def ic_summary(ic: pd.Series, lag: int = 21, alpha: float = 0.05) -> dict:
    """Mean IC with HAC CI, plus ICIR (mean / std, not annualised) and share of positive dates."""
    ic = pd.Series(ic).dropna()
    out = newey_west_mean(ic, lag=lag, alpha=alpha)
    std = ic.std(ddof=1)
    out.update({"median": float(ic.median()) if len(ic) else np.nan,
                "std": float(std) if len(ic) > 1 else np.nan,
                "icir": float(ic.mean() / std) if len(ic) > 1 and std > 0 else np.nan,
                "pct_positive": float((ic > 0).mean()) if len(ic) else np.nan})
    return out


def ic_by_fold(ic: pd.Series, folds: pd.DataFrame, lag: int = 21) -> pd.DataFrame:
    """Per-fold IC summary. folds needs columns fold, start, end (inclusive dates of each validation block)."""
    ic = pd.Series(ic).dropna()
    rows = []
    for f in folds.itertuples(index=False):
        part = ic[(ic.index >= pd.Timestamp(f.start)) & (ic.index <= pd.Timestamp(f.end))]
        rows.append({"fold": f.fold, "start": f.start, "end": f.end, **ic_summary(part, lag=lag)})
    table = pd.DataFrame(rows)
    overall_sign = np.sign(ic.mean())
    table.attrs["pct_folds_same_sign"] = float((np.sign(table["mean"]) == overall_sign).mean())
    return table


def paired_delta_ic(ic_a: pd.Series, ic_b: pd.Series, lag: int = 21, alpha: float = 0.05) -> dict:
    """Mean of IC_a - IC_b on common dates with a HAC CI (e.g. Ridge minus Rule)."""
    diff = (pd.Series(ic_a) - pd.Series(ic_b)).dropna()
    return newey_west_mean(diff, lag=lag, alpha=alpha)


def benjamini_hochberg(pvalues: pd.Series, alpha: float = 0.05) -> pd.DataFrame:
    """BH false-discovery-rate adjustment. Returns p, p_adj (monotone, capped at 1) and reject."""
    p = pd.Series(pvalues, dtype=float)
    valid = p.dropna()
    m = len(valid)
    order = valid.sort_values()
    ranked = order * m / np.arange(1, m + 1)
    p_adj_sorted = np.minimum.accumulate(ranked[::-1])[::-1].clip(upper=1.0)
    p_adj = pd.Series(p_adj_sorted.to_numpy(), index=order.index).reindex(p.index)
    return pd.DataFrame({"p": p, "p_adj": p_adj, "reject": p_adj <= alpha})
