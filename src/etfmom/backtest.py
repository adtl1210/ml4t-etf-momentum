"""M2-08: monthly backtest engine.

Timeline for each decision date d (last session of a month):
  1. scores known at the close of d -> target weights (top 2 with score > 0, 50% each);
  2. vol gate: if spy_rvol_pct(d) > 0.80, halve the target;
  3. kill-switch: drawdown of the strategy NAV marked at the open of d (known before the fill);
  4. trade at the open of the next session e = d+1, paying costs on |dw| from the drifted weights;
  5. hold until the next fill; daily NAV is marked at opens with total returns, cash earns cash_rate(d).

A holding period is only simulated if its end (the next fill) is inside the data, so the last
development decision whose holding would run into 2024 is dropped.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from etfmom.costs import trade_cost


@dataclass
class BacktestConfig:
    top_n: int = 2
    max_weight: float = 0.5
    vol_gate: bool = True
    vol_gate_pct: float = 0.80
    kill_switch: bool = True
    ks_halve: float = 0.10
    ks_stop_new: float = 0.15
    ks_exit: float = 0.20
    ks_cooldown: int = 3
    half_spread_bp: float | dict = 5.0
    commission_per_share: float = 0.0035


@dataclass
class BacktestResult:
    periods: pd.DataFrame
    weights: pd.DataFrame
    nav: pd.Series = field(repr=False)


def top_n_weights(scores: pd.Series, n: int = 2, cap: float = 0.5) -> pd.Series:
    """Equal weight (cap each) on the top-n scores that are strictly positive; the rest is cash."""
    s = scores.dropna()
    chosen = s[s > 0].sort_values(ascending=False, kind="stable").head(n)
    w = pd.Series(0.0, index=scores.index)
    w[chosen.index] = cap
    return w


def _wide(panel: pd.DataFrame, col: str) -> pd.DataFrame:
    return panel.pivot(index="date", columns="symbol", values=col).sort_index()


def run_backtest(panel: pd.DataFrame, scores: pd.DataFrame, cfg: BacktestConfig | None = None,
                 spy_rvol_pct: pd.Series | None = None) -> BacktestResult:
    """scores: index = decision dates, columns = symbols (higher = better). NaN score = not eligible."""
    cfg = cfg or BacktestConfig()
    ret_oo = _wide(panel, "ret_oo")
    opens = _wide(panel, "open")
    cash = panel.groupby("date")["cash_rate"].first().reindex(ret_oo.index)
    sessions = ret_oo.index
    pos = pd.Series(np.arange(len(sessions)), index=sessions)
    symbols = list(ret_oo.columns)

    decisions = [d for d in scores.index if d in pos.index]
    nav, peak, cooldown = 1.0, 1.0, 0
    nav_at_decision = 1.0                       # NAV marked at the open of the decision day
    held = pd.Series(0.0, index=symbols)          # drifted weights before the next trade
    nav_path, rows, wrows = {}, [], {}

    for k, d in enumerate(decisions):
        if k + 1 >= len(decisions):
            break  # no next fill: the holding period cannot be closed inside the data
        e_i, end_i = pos[d] + 1, pos[decisions[k + 1]] + 1
        if end_i >= len(sessions):
            break  # the next fill would be after the last development session
        # --- drawdown uses only NAV marks up to the open of d (known before the close of d)
        if cooldown == 0:
            peak = max(peak, nav_at_decision)
        dd = 1 - nav_at_decision / peak
        target = top_n_weights(scores.loc[d, symbols], cfg.top_n, cfg.max_weight)
        gate_on = bool(cfg.vol_gate and spy_rvol_pct is not None and spy_rvol_pct.get(d, np.nan) > cfg.vol_gate_pct)
        if gate_on:
            target *= 0.5
        ks_state = "normal"
        if cfg.kill_switch:
            if cooldown > 0:
                ks_state, target = "cooldown", target * 0.0
                cooldown -= 1
                if cooldown == 0:
                    peak = nav_at_decision  # reset: drawdown restarts from the current NAV
            elif dd >= cfg.ks_exit:
                # cash for ks_cooldown rebalances in total, counting this one
                ks_state, target, cooldown = "exit", target * 0.0, cfg.ks_cooldown - 1
            elif dd >= cfg.ks_stop_new:
                ks_state = "stop_new"
                target = np.minimum(target, held) * 0.5
            elif dd >= cfg.ks_halve:
                ks_state, target = "halve", target * 0.5
            elif dd >= 0.05:
                ks_state = "watch"

        e = sessions[e_i]
        cost = trade_cost(target.to_dict(), held.to_dict(), opens.loc[e].to_dict(), cfg.half_spread_bp,
                          cfg.commission_per_share)
        turnover = float((target - held).abs().sum())
        nav_start = nav * (1 - cost)

        # --- hold from open e to open of the next fill, marking daily at opens
        w_cash = 1 - target.sum()
        daily_cash = cash.loc[d] / 252
        growth = (1 + ret_oo.iloc[e_i + 1:end_i + 1].fillna(0.0)).cumprod()
        asset_val = growth.mul(target, axis=1)
        cash_val = w_cash * (1 + daily_cash) ** np.arange(1, len(growth) + 1)
        port = asset_val.sum(axis=1) + cash_val
        marks = nav_start * port
        nav_path.update(marks.to_dict())
        # Peak/drawdown for the next decision may only use marks up to the open of that decision day
        next_d = sessions[end_i - 1]
        known = marks[marks.index <= next_d]
        if cooldown == 0 and len(known):
            peak = max(peak, float(known.max()))
        nav_at_decision = float(known.iloc[-1]) if len(known) else nav_start
        gross_ret = float(port.iloc[-1] - 1)
        nav = float(nav_start * port.iloc[-1])
        held = (asset_val.iloc[-1] / port.iloc[-1]).reindex(symbols).fillna(0.0)

        rows.append({"decision": d, "fill": e, "end": sessions[end_i], "gross_ret": gross_ret,
                     "cost": cost, "net_ret": (1 - cost) * (1 + gross_ret) - 1,
                     "cash_ret": (1 + daily_cash) ** len(growth) - 1, "turnover": turnover,
                     "exposure": float(target.sum()), "vol_gate": gate_on, "kill_switch": ks_state,
                     "drawdown_at_decision": dd, "nav": nav})
        wrows[d] = target

    periods = pd.DataFrame(rows)
    weights = pd.DataFrame(wrows).T.reindex(columns=symbols)
    return BacktestResult(periods=periods, weights=weights, nav=pd.Series(nav_path, name="nav").sort_index())
