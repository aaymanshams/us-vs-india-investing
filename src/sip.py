"""Monthly SIP simulation, XIRR and the FX cost check."""
import numpy as np
import pandas as pd

from src.analysis import annual_volatility, max_drawdown

US_SERIES = {"voo_inr", "qqq_inr"}

PLANS = {
    "100% India": {"nifty_inr": 1.0},
    "100% US (S&P 500)": {"voo_inr": 1.0},
    "70% India / 30% US": {"nifty_inr": 0.7, "voo_inr": 0.3},
}


def sip_dates(prices, start=None):
    """First trading day of every month from `start`."""
    dates = prices.loc[start:].index if start else prices.index
    return pd.DatetimeIndex(pd.Series(dates).groupby(dates.to_period("M")).first().values)


def simulate(prices, weights, amount=10_000, start=None, us_cost=0.0):
    """Buy `amount` rupees each month, split by `weights`, at that day's close.

    us_cost is a one-time cost (fraction) taken off every rupee sent to the US.
    Each instalment is split by weight; there is no rebalancing.
    Returns a daily frame with units, invested, value and a unit-value index.
    """
    prices = prices.loc[start:] if start else prices
    buy_days = sip_dates(prices)
    flow = pd.Series(0.0, index=prices.index)
    flow[buy_days] = amount

    value = pd.Series(0.0, index=prices.index)
    for col, w in weights.items():
        cost = us_cost if col in US_SERIES else 0.0
        units = (flow * w * (1 - cost) / prices[col]).cumsum()
        value += units * prices[col]

    # time-weighted daily return: strip out the new money before comparing values
    prev = value.shift()
    ret = ((value - flow) / prev - 1).where(prev > 0)
    index = (1 + ret.fillna(0)).cumprod()

    return pd.DataFrame({"flow": flow, "invested": flow.cumsum(), "value": value,
                         "ret": ret, "index": index})


def xirr(dates, amounts):
    """Annual rate r where the sum of amount / (1 + r) ** (days / 365) is zero.

    Money paid in is negative, money received is positive. Solved by bisection.
    """
    dates = pd.DatetimeIndex(dates)
    t = np.asarray((dates - dates[0]).days, dtype=float) / 365.0
    amounts = np.asarray(amounts, dtype=float)
    npv = lambda r: np.sum(amounts / (1 + r) ** t)

    low, high = -0.99, 10.0
    if npv(low) * npv(high) > 0:
        return np.nan
    for _ in range(200):
        mid = (low + high) / 2
        if npv(low) * npv(mid) <= 0:
            high = mid
        else:
            low = mid
    return (low + high) / 2


def sip_xirr(result):
    flows = result.loc[result["flow"] > 0, "flow"]
    dates = list(flows.index) + [result.index[-1]]
    amounts = list(-flows.values) + [result["value"].iloc[-1]]
    return xirr(dates, amounts)


def summary(prices, plans=PLANS, amount=10_000, start=None, us_cost=0.0):
    rows = []
    for name, weights in plans.items():
        res = simulate(prices, weights, amount, start, us_cost)
        rows.append({
            "plan": name,
            "months": int((res["flow"] > 0).sum()),
            "invested": res["invested"].iloc[-1],
            "final_value": res["value"].iloc[-1],
            "gain": res["value"].iloc[-1] - res["invested"].iloc[-1],
            "xirr": sip_xirr(res),
            "volatility": annual_volatility(res["index"]),
            "max_drawdown": max_drawdown(res["index"])["max_drawdown"],
        })
    return pd.DataFrame(rows).set_index("plan")


def breakeven_cost(prices, us="voo_inr", india="nifty_inr"):
    """One-time cost on US money at which a lump sum in the US would only match India."""
    us_mult = prices[us].iloc[-1] / prices[us].iloc[0]
    india_mult = prices[india].iloc[-1] / prices[india].iloc[0]
    return 1 - india_mult / us_mult
