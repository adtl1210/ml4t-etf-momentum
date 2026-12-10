"""BUILT-IN SYNTHETIC FIXTURES ONLY; never reads or accepts real holdout data."""
from collections import defaultdict
from math import floor, isfinite
from pathlib import Path
import sys
import pandas as pd
import exchange_calendars as xcals

PROTOTYPE = Path(__file__).resolve().parents[1] / 'final_risk_prototype'
sys.path.insert(0, str(PROTOTYPE))
from settlement_calendar_synthetic import standard_settlement_business_days
from recovery_ramp import RampState, step as ramp_step, settle_recovery_target
from risk_calibration import NoBuyState, no_buy_step, thresholds


def simulate(daily, decisions, market, *, scenario='normal', candidate='C', fee_bps=5., initial_nav=100_000., development=False):
    """Run invented daily bars. Mark close and create orders for next open.

    `daily`: date/ticker/open/close/distribution/adv20_shares. `decisions` maps
    a month-end close date to per-symbol unscaled target weights. `market` maps
    every simulated close to {vol, q80, above_ma200, mom63_positive}; it is the
    caller's responsibility to supply time-causal information and train-only q80.
    No splits, reinvestable dividends, partial trading sessions or holdout allowed.
    """
    if development is not True: raise ValueError('explicit development-only scope required')
    fee_rate = fee_bps / 10000.
    if not isfinite(fee_rate) or fee_rate < 0 or not isfinite(initial_nav) or initial_nav <= 0:
        raise ValueError('invalid account assumptions')
    frame = daily.copy()
    required = {'date','ticker','open','close','distribution','adv20_shares'}
    if not required.issubset(frame.columns) or frame.empty: raise ValueError('incomplete panel')
    frame['date'] = pd.to_datetime(frame.date)
    expected, expected_decisions, expected_market = fixture(scenario)
    if not frame.reset_index(drop=True).equals(expected) or decisions != expected_decisions or market != expected_market:
        raise ValueError('synthetic built-in fixture required; real data refused')
    days = sorted(frame.date.unique()); names = sorted(frame.ticker.unique())
    if not names or len(days)<2: raise ValueError('insufficient data')
    groups = {}
    for day, group in frame.groupby('date'):
        if set(group.ticker) != set(names): raise ValueError('incomplete cross section')
        rows = {r.ticker:r for r in group.itertuples()}; groups[pd.Timestamp(day)] = rows
        for r in rows.values():
            if any(not isfinite(float(x)) for x in (r.open,r.close,r.distribution,r.adv20_shares)) or min(r.open,r.close,r.adv20_shares)<=0 or r.distribution<0:
                raise ValueError('invalid bars')
    dayset = set(pd.Timestamp(d) for d in days)
    decisions = {pd.Timestamp(k):v for k,v in decisions.items()}
    market = {pd.Timestamp(k):v for k,v in market.items()}
    if not set(decisions).issubset(dayset) or set(market)!=dayset: raise ValueError('missing or unexpected dates')
    periods = sorted({pd.Timestamp(d).to_period('M') for d in days})
    # Every complete month represented before the last partial month needs a decision,
    # including an explicit empty dict when no ETF is eligible.
    for period in periods[:-1]:
        last = max(pd.Timestamp(d) for d in days if pd.Timestamp(d).to_period('M') == period)
        if last not in decisions: raise ValueError('missing monthly decision')
    for day, weights in decisions.items():
        if not isinstance(weights,dict) or not set(weights).issubset(names): raise ValueError('invalid signals')
        if any(not isfinite(float(w)) or w<0 or w>.2 for w in weights.values()) or sum(weights.values())>1+1e-9:
            raise ValueError('invalid target weights')
        if len([w for w in weights.values() if w>0])>5: raise ValueError('more than five ETF targets')
        later = [pd.Timestamp(d) for d in days if pd.Timestamp(d).year==day.year and pd.Timestamp(d).month==day.month and pd.Timestamp(d)>day]
        if later: raise ValueError('decision must be final supplied session of month')
    for date,row in market.items():
        if set(row) != {'vol','q80','above_ma200','mom63_positive'}: raise ValueError('invalid market inputs')
        if type(row['above_ma200']) is not bool or type(row['mom63_positive']) is not bool: raise ValueError('invalid market flags')
        chosen=candidate.get(date.year) if isinstance(candidate,dict) else candidate
        thresholds(chosen,float(row['vol']),float(row['q80']))
    cash=float(initial_nav); claims=0.; receivables=[]; lots={s:[] for s in names}; desired={s:0 for s in names}
    pending_cap={s:0.2 for s in names}; last_weights={}; peak=float(initial_nav); no_buy=NoBuyState()
    ramp=RampState(phase='NORMAL',multiplier=1.); prior_target={}; history=[]; trades=[]; events=[]
    def qty(symbol): return sum(lot['qty'] for lot in lots[symbol])
    def nav(prices): return cash + claims + sum(v for _,v in receivables) + sum(qty(s)*prices[s] for s in names)
    def settlement_lag(day): return standard_settlement_business_days(day.date()) + 1
    for idx, rawday in enumerate(days):
        day=pd.Timestamp(rawday); bars=groups[day]; op={s:float(bars[s].open) for s in names}; cl={s:float(bars[s].close) for s in names}
        remaining=[]
        for due,value in receivables:
            if due<=idx: cash+=value
            else: remaining.append((due,value))
        receivables=remaining
        for symbol in names: claims += qty(symbol)*float(bars[symbol].distribution)
        open_nav=nav(op); day_cost=0.; volume_used=defaultdict(int)
        for side in ('SELL','BUY'):
            for symbol in names:
                now=qty(symbol); delta=(now-desired[symbol]) if side=='SELL' else (desired[symbol]-now)
                if delta<=0: continue
                # Prior session ADV is used for the next open; no prior bar means no trade.
                if idx==0: continue
                previous=groups[pd.Timestamp(days[idx-1])][symbol]
                capacity=max(0,floor(.01*float(previous.adv20_shares))-volume_used[symbol])
                if side=='SELL': amount=min(delta,capacity,sum(lot['qty'] for lot in lots[symbol] if lot['due']<=idx))
                else:
                    cap=pending_cap[symbol]; room=max(0,(cap*nav(op)-now*op[symbol])/(op[symbol]*(1+cap*fee_rate)))
                    amount=min(delta,capacity,floor(cash/(op[symbol]*(1+fee_rate))),floor(room))
                amount=int(amount)
                if amount<=0: continue
                notional=amount*op[symbol]; cost=notional*fee_rate; day_cost+=cost; volume_used[symbol]+=amount
                if side=='BUY':
                    cash-=notional+cost;lots[symbol].append({'qty':amount,'due':idx+settlement_lag(day)})
                else:
                    left=amount
                    for lot in lots[symbol]:
                        if lot['due']>idx: continue
                        take=min(left,lot['qty']);lot['qty']-=take;left-=take
                        if left==0: break
                    lots[symbol]=[x for x in lots[symbol] if x['qty']]
                    receivables.append((idx+settlement_lag(day),notional-cost))
                trades.append({'date':day,'ticker':symbol,'side':side,'shares':amount,'notional':notional,'cost':cost})
        if abs(nav(op)-(open_nav-day_cost))>1e-6 or cash < -1e-7: raise AssertionError('accounting identity')
        value=nav(cl);peak=max(peak,value); dd=1-value/peak
        info=market[day]; high=info['vol']>info['q80']; chosen=candidate.get(day.year) if isinstance(candidate,dict) else candidate
        alert,reduce,nobuy=thresholds(chosen,info['vol'],info['q80'])
        previous_latched=no_buy.trigger_date is not None
        # Compare NAV against a scaled peak at the hard boundary; computing
        # 1 - NAV/peak alone can round an exact 20% loss just below 0.20.
        if value <= peak * .8:
            no_buy=NoBuyState(no_buy.trigger_date, True)
        no_buy,released=no_buy_step(no_buy,decision_date=day.date().isoformat(),drawdown=dd,no_buy_threshold=nobuy,
                 is_month_end=day in decisions,spy_above_ma200=info['above_ma200'],spy_mom63_positive=info['mom63_positive'])
        latched=no_buy.trigger_date is not None and not released
        signal=info['above_ma200'] and info['mom63_positive']; achieved=None; canceled={}
        target_before=dict(prior_target)
        held={s:qty(s) for s in names}; marks={s:held[s]*cl[s] for s in names}
        if (day in decisions and ramp.phase in {'ACTIVE','FULL_PENDING'} and signal and not latched and not no_buy.hard_stopped):
            # An empty new eligible universe cannot advance the ramp, even if
            # the preceding target was reached. Ordinary sales still apply.
            if any(w > 0 for w in decisions[day].values()):
                desired,canceled,achieved=settle_recovery_target(prior_target,marks,desired,held)
            else:
                achieved=False
        action=ramp_step(ramp,close_date=day.date(),is_month_end=day in decisions,no_buy_latched=latched,
                         hard_stopped=no_buy.hard_stopped,released_today=released,market_signal=signal,
                         prior_target_achieved=achieved)
        ramp=action.state
        mult=(.5 if high else 1.)*(.5 if dd>=reduce else 1.)*(action.target_multiplier if action.target_multiplier is not None else 1.)
        if no_buy.hard_stopped:
            desired={s:0 for s in names}
        elif day in decisions:
            last_weights=decisions[day]
            # This first synthetic prototype retains the current recovery level when unfinished.
            weights={s:float(last_weights.get(s,0.))*mult for s in names}
            desired={s:floor(value*weights[s]/cl[s]) for s in names}
            pending_cap={s:.2*mult for s in names}
            if not action.allow_buys: desired={s:min(desired[s],held[s]) for s in names}
            if ramp.phase in {'ACTIVE','FULL_PENDING'}:
                prior_target={s:value*weights[s] for s in names if weights[s]>0}
        elif dd>=reduce:
            # Risk reduction can sell on the next open; it never adds a buy.
            for s in names:
                risk_target=floor(value*float(last_weights.get(s,0.))*mult/cl[s])
                desired[s]=min(desired[s],held[s],risk_target)
        if not action.allow_buys: desired={s:min(desired[s],held[s]) for s in names}
        events.append({'date':day,'candidate':chosen,'phase':ramp.phase,'reason':action.reason,'dd':dd,'no_buy':latched,
                       'hard_stop':no_buy.hard_stopped,'recovery_mult':action.target_multiplier,
                       'canceled_buys':dict(canceled),'achieved':achieved,'triggered':latched and not previous_latched,
                       'previous_recovery_target_usd':target_before,'new_recovery_target_usd':dict(prior_target),
                       'desired_shares_next_open':dict(desired)})
        history.append({'date':day,'nav':value,'cash':cash,'receivables':sum(v for _,v in receivables),
                        'dividend_claim':claims,'position_value':sum(marks.values()),'gross':sum(marks.values())/value,
                        'cost':day_cost,**{f'shares_{s}':held[s] for s in names}})
    return {'nav':pd.DataFrame(history),'trades':pd.DataFrame(trades),'events':events}



def fixture(scenario='normal'):
    """Generate invented constant-price 2023-25 accounts; never reads files."""
    if scenario not in ('normal','crash'):
        raise ValueError('unknown synthetic fixture')
    cal=xcals.get_calendar('XNYS',start='2023-01-01',end='2026-01-01')
    dates=pd.DatetimeIndex(cal.sessions_in_range('2023-12-29','2025-12-31')).tz_localize(None)
    names=['A','B','C','D','SPY']
    bars=[]
    for d in dates:
        price=70. if scenario=='crash' and pd.Timestamp('2024-07-01')<=d<=pd.Timestamp('2024-07-02') else 100.
        for sym in names:
            dist=.25 if d in (pd.Timestamp('2024-06-14'),pd.Timestamp('2025-06-13')) else 0.
            bars.append({'date':d,'ticker':sym,'open':price,'close':price,'distribution':dist,'adv20_shares':1000000.})
    bars=pd.DataFrame(bars)
    ends=pd.Series(dates,index=dates).groupby(dates.to_period('M')).max()
    decisions={d:{s:.2 for s in names} for d in ends}
    market={d:{'vol':.1,'q80':.2,'above_ma200':True,'mom63_positive':True} for d in dates}
    return bars,decisions,market


def run_fixture(scenario='normal'):
    bars,decisions,market=fixture(scenario)
    return simulate(bars,decisions,market,scenario=scenario,development=True)
