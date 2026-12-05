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


# ---------- Q3: risk ----------

def annual_returns(prices, cols=FUNDS):
    return year_end_values(prices)[cols].pct_change().dropna()


def month_end(series):
    """Month-end values, with the first day kept as the starting point."""
    ends = series.groupby(series.index.to_period("M")).tail(1)
    return pd.concat([series.iloc[:1], ends]).loc[lambda s: ~s.index.duplicated()]


def annual_volatility(series):
    """Yearly volatility from monthly returns of a price or value series.

    Monthly rather than daily returns: the US market closes after India's and
    after Yahoo's USD/INR quote, so daily INR returns of US funds mix two
    different days and look noisier than they are.
    """
    return month_end(series).pct_change().std() * np.sqrt(12)


def drawdown(series):
    return series / series.cummax() - 1


def max_drawdown(series):
    """Depth, peak, trough, recovery date and recovery time of the worst fall."""
    dd = drawdown(series)
    trough = dd.idxmin()
    peak = series.loc[:trough].idxmax()
    after = series.loc[trough:]
    recovered = after[after >= series.loc[peak]]
    recovery = recovered.index[0] if len(recovered) else None
    return {
        "max_drawdown": dd.min(),
        "peak": peak,
        "trough": trough,
        "recovery": recovery,
        "days_to_recover": (recovery - trough).days if recovery is not None else None,
        "days_peak_to_recovery": (recovery - peak).days if recovery is not None else None,
    }


def covid_crash(series):
    """Peak-to-trough fall in Feb-Mar 2020 and when the Feb peak was regained."""
    window = series.loc[COVID_START:COVID_END]
    out = max_drawdown(window)
    after = series.loc[out["trough"]:]
    recovered = after[after >= series.loc[out["peak"]]]
    out["recovery"] = recovered.index[0] if len(recovered) else None
    out["days_to_recover"] = ((out["recovery"] - out["trough"]).days
                              if out["recovery"] is not None else None)
    return out


def risk_table(prices, cols=FUNDS):
    yearly = annual_returns(prices, cols)
    rows = []
    for col in cols:
        dd = max_drawdown(prices[col])
        covid = covid_crash(prices[col])
        rows.append({
            "option": LABELS[col],
            "volatility": annual_volatility(prices[col]),
            "worst_year": int(yearly[col].idxmin()),
            "worst_year_return": yearly[col].min(),
            "max_drawdown": dd["max_drawdown"],
            "mdd_peak": dd["peak"].date(),
            "mdd_trough": dd["trough"].date(),
            "mdd_recovery": dd["recovery"].date() if dd["recovery"] is not None else None,
            "mdd_days_to_recover": dd["days_to_recover"],
            "covid_fall": covid["max_drawdown"],
            "covid_days_to_recover": covid["days_to_recover"],
        })
    return pd.DataFrame(rows).set_index("option")


# ---------- Q4: rolling CAGR ----------

def rolling_cagr(month_values, years, cols=FUNDS):
    months = 12 * years
    return ((month_values[cols] / month_values[cols].shift(months)) ** (1 / years) - 1).dropna()


def rolling_summary(roll, us="voo_inr", india="nifty_inr"):
    gap = roll[us] - roll[india]
    return {
        "windows": len(gap),
        "us_beat_india_pct": (gap > 0).mean(),
        "median_gap": gap.median(),
        "mean_gap_when_us_won": gap[gap > 0].mean(),
        "mean_gap_when_india_won": -gap[gap < 0].mean() if (gap < 0).any() else 0.0,
        "best_india_gap": -gap.min(),
        "best_india_window_end": gap.idxmin(),
    }


def india_win_periods(roll, us="voo_inr", india="nifty_inr", margin=0.02):
    """Runs of consecutive window end-months where India beat the US by > margin."""
    gap = roll[india] - roll[us]
    wins = gap > margin
    runs = (wins != wins.shift()).cumsum()
    rows = []
    for _, chunk in gap[wins].groupby(runs[wins]):
        rows.append({"first_window_end": chunk.index[0].date(),
                     "last_window_end": chunk.index[-1].date(),
                     "months": len(chunk), "max_india_lead": chunk.max()})
    return pd.DataFrame(rows)


# ---------- Q5: correlation ----------

def correlations(monthly_rets):
    pairs = [("voo_inr", "nifty_inr"), ("qqq_inr", "nifty_inr"),
             ("voo_usd", "nifty_inr"), ("voo_inr", "qqq_inr")]
    return pd.Series({f"{a} vs {b}": monthly_rets[a].corr(monthly_rets[b]) for a, b in pairs})


def rolling_correlation(monthly_rets, a="voo_inr", b="nifty_inr", months=36):
    return monthly_rets[a].rolling(months).corr(monthly_rets[b]).dropna()


def mix_volatility(monthly_rets, india_weight=0.7, us="voo_inr"):
    """Volatility of a monthly-rebalanced mix vs the weighted average of the two alone.

    The gap between the two numbers is the diversification benefit.
    """
    mix = india_weight * monthly_rets["nifty_inr"] + (1 - india_weight) * monthly_rets[us]
    vol = lambda r: r.std() * np.sqrt(12)
    return {
        "india_vol": vol(monthly_rets["nifty_inr"]),
        "us_vol": vol(monthly_rets[us]),
        "weighted_avg_vol": india_weight * vol(monthly_rets["nifty_inr"])
                            + (1 - india_weight) * vol(monthly_rets[us]),
        "mix_vol": vol(mix),
    }
