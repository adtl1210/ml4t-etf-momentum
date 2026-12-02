"""Revised monthly engine with5bps scenario cost and latched prior-close risk.
Source-field share cash-account diagnostic; dividend payable dates unresolved.

EXPERIMENTAL COPY: matched pay dates release cash; unknown dates remain restricted.
This is not a certified US broker, fully reconciled dividends or a PIT simulation.
"""
import math
import numpy as np
import pandas as pd
from .kill_switch import StrictKillSwitch
from .costs import transaction_cost
from .dividend_ledger import DividendLedger

def release_lag(day):
    day=pd.Timestamp(day)
    return 4 if day<pd.Timestamp('2017-09-05') else (3 if day<pd.Timestamp('2024-05-28') else 2)

def allocate(scores,vols,eligible,allocator='equal_weight',scale=1.):
    selected=sorted([s for s in scores if eligible.get(s,False)],key=lambda s:(-scores[s],s))[:2]
    if not selected:return {}
    if allocator=='equal_weight':return {s:.5*scale for s in selected}
    inv={s:1/max(vols[s],1e-8) for s in selected};den=sum(inv.values());budget=len(selected)*.5
    return {s:min(.5,budget*inv[s]/den)*scale for s in selected}

class MonthlyCashEngine:
    def __init__(self,daily,start,end,verified_pay_dates=None):
        self.verified_pay_dates = dict(verified_pay_dates or {})
        self.names=sorted(daily.ticker.unique());self.dates=sorted(daily.loc[daily.date.between(start,end),'date'].unique())
        self.rows={pd.Timestamp(day):{r.ticker:r for r in g.itertuples()} for day,g in daily.groupby('date') if pd.Timestamp(start)<=day<=pd.Timestamp(end)}
        self.previous_session_closes = None
        self.previous_session_date = None
        earlier = daily.loc[daily.date < pd.Timestamp(start)]
        if not earlier.empty:
            previous = earlier.loc[earlier.date.eq(earlier.date.max())]
            if not previous.ticker.duplicated().any() and set(previous.ticker) == set(self.names):
                self.previous_session_date = pd.Timestamp(earlier.date.max())
                self.previous_session_closes = {r.ticker: float(r.close) for r in previous.itertuples()}
        self.lag_adv={}
        for s,g in daily.sort_values('date').groupby('ticker'):
            for row,adv in zip(g.itertuples(),g.adv20_shares.shift(1)):self.lag_adv[(pd.Timestamp(row.date),s)]=adv

    def run(self,signals,per_leg_bps=5.,kill_switch=True,max_name_target=.5,
            seed_previous_close=False,liquidate_at_end=True,expected_prior_session=None):
        """Run one cash account. Optional boundary controls require prior review.

        Defaults preserve the historical development replay. The seed contains
        only the latest prior session's closes and no prior account holdings.
        """
        if not isinstance(seed_previous_close,bool) or not isinstance(liquidate_at_end,bool):
            raise ValueError('Boundary controls must be boolean')
        if not seed_previous_close and expected_prior_session is not None:
            raise ValueError('Expected prior-session date requires seeding')
        if seed_previous_close and (expected_prior_session is None or
                pd.Timestamp(expected_prior_session) != self.previous_session_date):
            raise ValueError('Expected prior-session date is missing or mismatched')
        if seed_previous_close and (self.previous_session_closes is None or
                any(not np.isfinite(p) or p <= 0 for p in self.previous_session_closes.values())):
            raise ValueError('Complete positive prior-session closes required')
        cash=100000.;dividend_ledger=DividendLedger();lots={s:[] for s in self.names};receivables=[];desired={s:0 for s in self.names}
        nav_prev=100000.;previous_prices=dict(self.previous_session_closes) if seed_previous_close else {};last_nav=100000.;history=[];trades=[];events=[];holdings=[]
        def qty(s):return sum(l['qty'] for l in lots[s])
        def pending():return sum(x['amount'] for x in receivables)
        def nav(prices):return cash+pending()+dividend_ledger.outstanding+sum(qty(s)*prices[s] for s in self.names)
        friction=transaction_cost(1.,per_leg_bps)
        risk=StrictKillSwitch(cash);last_stage=0;last_weights={}
        for i,day in enumerate(self.dates):
            day=pd.Timestamp(day);rows=self.rows[day];action=risk.observe_previous_close(nav_prev);risk_stage=action.stage if kill_switch else 0;mult=action.investment_multiplier if kill_switch else 1.;op={s:float(rows[s].open) for s in self.names};cl={s:float(rows[s].close) for s in self.names}
            paid,paid_claims=dividend_ledger.advance(day.date())
            cash+=paid
            for claim in paid_claims:
                events.append(dict(date=day,ticker=claim.symbol,kind='verified_dividend_paid',amount=claim.amount))
            for z in receivables:
                if z['due']==i:cash+=z['amount'];events.append(dict(date=day,kind='sale_cash_released',amount=z['amount']))
            receivables=[z for z in receivables if z['due']>i]
            # Entitlement determined before ex-date open orders; includes owned unsettled buys.
            for s in self.names:
                amount=qty(s)*float(rows[s].distribution)
                if amount:
                    payable=self.verified_pay_dates.get((s,day.date()))
                    immediate=dividend_ledger.book(s,day.date(),amount,payable)
                    cash+=immediate
                    kind='verified_dividend_paid_same_day' if immediate else ('verified_dividend_receivable' if payable else 'unverified_dividend_receivable_no_release')
                    events.append(dict(date=day,ticker=s,kind=kind,amount=amount,payable_date=str(payable) if payable else ''))
            if day in signals:
                last_weights=signals[day];weights={s:w*mult for s,w in last_weights.items()}
                if sum(weights.values())>1+1e-9 or any(w<0 or w>max_name_target+1e-9 for w in weights.values()):raise ValueError('Invalid target weights')
                for s in self.names:
                    desired[s]=math.floor(nav_prev*weights.get(s,0)/previous_prices[s]) if s in previous_prices else 0
            # Escalations act daily, never wait for another monthly rebalance.
            if risk_stage>last_stage and risk_stage>=2 and day not in signals:
                for s in self.names:
                    risk_target=math.floor(nav_prev*last_weights.get(s,0)*mult/previous_prices[s]) if s in previous_prices else 0
                    desired[s]=min(desired[s],qty(s),risk_target)
            if risk_stage>=3:desired={s:min(desired[s],qty(s)) for s in self.names}
            if risk_stage>=4:desired={s:0 for s in self.names}
            last_stage=risk_stage
            if liquidate_at_end and i==len(self.dates)-1:desired={s:0 for s in self.names}
            before=nav(op);cost_today=0.;turnover=0.;used={s:0. for s in self.names}
            for side in ['SELL','BUY']:
                for s in self.names:
                    current=qty(s);delta=current-desired[s] if side=='SELL' else desired[s]-current
                    if delta<=0:continue
                    p=op[s];adv=self.lag_adv[(day,s)]
                    if not np.isfinite(p) or p<=0 or not np.isfinite(adv) or adv<=0:continue
                    capacity=max(0,math.floor(.01*adv-used[s]))
                    if side=='SELL':
                        available=sum(l['qty'] for l in lots[s] if l['due']<=i)
                        amount=min(delta,available,capacity)
                    else:
                        cap=max_name_target*mult
                        room=max(0,(cap*nav(op)-current*p)/(p*(1+cap*friction)))
                        amount=min(delta,math.floor(cash/(p*(1+friction))),capacity,math.floor(room))
                    amount=int(amount)
                    if amount<=0:continue
                    notional=amount*p;fee=notional*friction;cost_today+=fee;turnover+=notional;used[s]+=amount
                    if side=='BUY':
                        cash-=notional+fee;lots[s].append(dict(qty=amount,due=i+release_lag(day),bought=i))
                    else:
                        left=amount
                        for lot in lots[s]:
                            if lot['due']>i:continue
                            take=min(left,lot['qty']);lot['qty']-=take;left-=take
                            if take:holdings.append((i-lot['bought'],take*p))
                            if left==0:break
                        lots[s]=[l for l in lots[s] if l['qty']]
                        receivables.append(dict(amount=notional-fee,due=i+release_lag(day)))
                    trades.append(dict(date=day,ticker=s,side=side,shares=amount,price=p,notional=notional,cost=fee,release_index=i+release_lag(day)))
            after=nav(op)
            if abs(after-(before-cost_today))>1e-6:raise AssertionError('Cash/NAV cost identity failed')
            if cash< -1e-7 or any(qty(s)<0 for s in self.names):raise AssertionError('Borrowing/shorting')
            last_nav=nav(cl);values={s:qty(s)*cl[s] for s in self.names};gross=sum(values.values())/last_nav
            if gross>1+1e-8:raise AssertionError('Gross leverage above one')
            history.append(dict(date=day,nav=last_nav,prior_close_nav=nav_prev,risk_stage=risk_stage,risk_drawdown=action.drawdown,risk_peak=risk.peak,risk_multiplier=mult,cash=cash,sale_receivables=pending(),distribution_receivables=dividend_ledger.outstanding,position_value=sum(values.values()),gross_exposure=gross,max_name_weight=max(values.values())/last_nav,cost=cost_today,traded_notional=turnover,**{f'shares_{s}':qty(s) for s in self.names}))
            nav_prev=last_nav;previous_prices=cl
        hold=sum(d*v for d,v in holdings)/sum(v for d,v in holdings) if holdings else float('nan')
        return dict(nav=pd.DataFrame(history),trades=pd.DataFrame(trades),events=pd.DataFrame(events),average_closed_holding_sessions=hold)
