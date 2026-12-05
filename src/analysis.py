"""Growth, CAGR, currency split, risk, rolling returns and correlation."""
import numpy as np
import pandas as pd

from src.data import connect

LABELS = {
    "nifty_inr": "Nifty 50 (NIFTYBEES), INR",
    "voo_inr": "S&P 500 (VOO), INR",
    "qqq_inr": "Nasdaq-100 (QQQ), INR",
    "voo_usd": "S&P 500 (VOO), USD",
    "qqq_usd": "Nasdaq-100 (QQQ), USD",
    "usdinr": "USD/INR",
}
FUNDS = ["nifty_inr", "voo_inr", "qqq_inr", "voo_usd", "qqq_usd"]
COVID_START, COVID_END = "2020-02-01", "2020-03-31"


# ---------- loading ----------

def load_prices(con=None):
    """Daily prices, one column per series, indexed by date."""
    con = con or connect()
    df = con.execute("SELECT * FROM prices ORDER BY date").df()
    return df.set_index(pd.to_datetime(df["date"])).drop(columns="date")


def load_daily_returns(con=None):
    con = con or connect()
    df = con.execute("SELECT date, series, ret FROM daily_returns").df()
    return df.pivot(index="date", columns="series", values="ret").sort_index()


def load_monthly(con=None):
    """Month-end values and monthly returns (wide tables)."""
    con = con or connect()
    df = con.execute("SELECT month, series, value, ret FROM monthly_returns").df()
    values = df.pivot(index="month", columns="series", values="value").sort_index()
    rets = df.pivot(index="month", columns="series", values="ret").sort_index().iloc[1:]
    return values, rets


# ---------- Q1: growth and CAGR ----------

def years_between(start, end):
    return (pd.Timestamp(end) - pd.Timestamp(start)).days / 365.25


def cagr(first, last, years):
    return (last / first) ** (1 / years) - 1


def growth(prices, amount=100_000, cols=FUNDS):
    """Value of `amount` rupees invested on the first day.

    USD columns assume the exchange rate stayed at its starting level,
    i.e. the pure market return without any currency effect.
    """
    return prices[cols] / prices[cols].iloc[0] * amount


def growth_table(prices, amount=100_000, us_cost=0.0):
    """Final value and CAGR for each option. us_cost is a one-time cost on US money."""
    years = years_between(prices.index[0], prices.index[-1])
    rows = []
    for col in FUNDS:
        multiple = prices[col].iloc[-1] / prices[col].iloc[0]
        if col != "nifty_inr":
            multiple *= 1 - us_cost
        row = {"option": LABELS[col], "final_inr": amount * multiple,
               "multiple": multiple, "cagr": multiple ** (1 / years) - 1}
        if col.endswith("_usd"):
            row["final_usd"] = amount / prices["usdinr"].iloc[0] * multiple
        rows.append(row)
    return pd.DataFrame(rows).set_index("option")


def year_end_values(prices):
    """Value at each year end, with the start date as the first row."""
    ends = prices.groupby(prices.index.year).tail(1)
    start = prices.iloc[[0]]
    out = pd.concat([start, ends])
    out.index = [prices.index[0].year - 1] + list(ends.index.year)
    return out


# ---------- Q2: currency split ----------

def currency_split(prices, fund="voo"):
    """Split the INR return of a US fund into market return (USD) and currency effect.

    (1 + INR return) = (1 + USD return) x (1 + change in USD/INR), so in log terms
    the two parts add up exactly. The share is the currency part of the log return.
    """
    years = years_between(prices.index[0], prices.index[-1])
    inr = prices[f"{fund}_inr"].iloc[-1] / prices[f"{fund}_inr"].iloc[0]
    usd = prices[f"{fund}_usd"].iloc[-1] / prices[f"{fund}_usd"].iloc[0]
    fx = prices["usdinr"].iloc[-1] / prices["usdinr"].iloc[0]
    return {
        "fund": fund.upper(),
        "inr_total_return": inr - 1,
        "usd_total_return": usd - 1,
        "fx_change": fx - 1,
        "inr_cagr": inr ** (1 / years) - 1,
        "usd_cagr": usd ** (1 / years) - 1,
        "fx_cagr": fx ** (1 / years) - 1,
        "currency_share": np.log(fx) / np.log(inr),
        "usdinr_start": prices["usdinr"].iloc[0],
        "usdinr_end": prices["usdinr"].iloc[-1],
    }


def yearly_currency_split(prices, fund="voo"):
    """Calendar-year market return (USD) and currency effect for one US fund."""
    year_end = year_end_values(prices)
    usd = year_end[f"{fund}_usd"].pct_change().dropna()
    fx = year_end["usdinr"].pct_change().dropna()
    inr = year_end[f"{fund}_inr"].pct_change().dropna()
    return pd.DataFrame({"market_usd": usd, "currency": fx, "total_inr": inr})
