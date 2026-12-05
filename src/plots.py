"""Matplotlib charts used by the notebook. Each function returns a figure."""
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

# one fixed color per series, used in every chart and in the dashboard
COLORS = {
    "voo": "#257de0",       # S&P 500
    "nifty": "#f47230",     # Nifty 50
    "mix": "#00b894",       # 70/30 SIP
    "qqq": "#f2a600",       # Nasdaq-100
    "currency": "#ee7fac",  # currency effect
}
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
INVESTED = "#8a8a8a"

SERIES_STYLE = {
    "nifty_inr": (COLORS["nifty"], "-", "Nifty 50, INR"),
    "voo_inr": (COLORS["voo"], "-", "S&P 500, INR"),
    "qqq_inr": (COLORS["qqq"], "-", "Nasdaq-100, INR"),
    "voo_usd": (COLORS["voo"], "--", "S&P 500, USD (no FX effect)"),
    "qqq_usd": (COLORS["qqq"], "--", "Nasdaq-100, USD (no FX effect)"),
}
PLAN_COLORS = {"100% India": COLORS["nifty"], "100% US (S&P 500)": COLORS["voo"],
               "70% India / 30% US": COLORS["mix"]}


def apply_style():
    mpl.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "font.size": 10,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": INK_2,
        "axes.titlecolor": INK,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "legend.frameon": False,
        "lines.linewidth": 2,
    })


def lakh(x, _=None):
    return f"₹{x / 1e5:.0f}L" if x >= 1e5 else f"₹{x / 1e3:.0f}k"


def pct(x, _=None):
    return f"{x:.0%}"


def _end_labels(ax, df, cols, fmt):
    """Write the last value next to each line, nudged apart so labels don't overlap."""
    ends = sorted(((df[c].iloc[-1], c) for c in cols), reverse=True)
    ymin, ymax = ax.get_ylim()
    gap = (ymax - ymin) * 0.045
    last_y = None
    for y, c in ends:
        y_text = y if last_y is None else min(y, last_y - gap)
        ax.annotate(fmt(df[c].iloc[-1]), xy=(df.index[-1], y_text), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9, color=INK)
        last_y = y_text


def growth_chart(growth, cols=("qqq_inr", "qqq_usd", "voo_inr", "voo_usd", "nifty_inr")):
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for c in cols:
        color, ls, label = SERIES_STYLE[c]
        ax.plot(growth.index, growth[c], color=color, ls=ls, label=label)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lakh))
    ax.set_title(f"Growth of ₹1 lakh invested on {growth.index[0]:%d %b %Y}")
    ax.set_ylabel("Value (₹)")
    _end_labels(ax, growth, cols, lambda v: lakh(v))
    ax.legend(loc="upper left")
    return fig


def currency_split_chart(yearly):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    x = range(len(yearly))
    w = 0.38
    ax.bar([i - w / 2 for i in x], yearly["market_usd"], width=w, color=COLORS["voo"],
           label="S&P 500 return in USD", edgecolor="white", linewidth=1)
    ax.bar([i + w / 2 for i in x], yearly["currency"], width=w, color=COLORS["currency"],
           label="Change in USD/INR (currency effect)", edgecolor="white", linewidth=1)
    ax.axhline(0, color=AXIS, lw=1)
    ax.set_xticks(list(x), [str(y) for y in yearly.index])
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(pct))
    ax.set_title("S&P 500 in rupees, by year: market return in USD and the rupee's fall")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower left")
    return fig


def drawdown_chart(prices, cols=("nifty_inr", "voo_inr", "qqq_inr")):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for c in cols:
        color, ls, label = SERIES_STYLE[c]
        dd = prices[c] / prices[c].cummax() - 1
        ax.plot(dd.index, dd, color=color, ls=ls, label=label, lw=1.4)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(pct))
    ax.set_title("Drawdown: fall from the previous peak (INR)")
    ax.legend(loc="lower left")
    return fig


def covid_chart(prices, cols=("nifty_inr", "voo_inr", "qqq_inr")):
    window = prices.loc["2020-01-01":"2020-12-31", list(cols)]
    base = window.loc[:"2020-02-19"].iloc[-1]
    indexed = window / base * 100
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for c in cols:
        color, ls, label = SERIES_STYLE[c]
        ax.plot(indexed.index, indexed[c], color=color, ls=ls, label=label)
    ax.axhline(100, color=AXIS, lw=1)
    ax.set_title("Covid crash in 2020, indexed to 100 on 19 Feb 2020 (INR)")
    ax.legend(loc="lower right")
    return fig


def rolling_chart(roll, years, cols=("nifty_inr", "voo_inr", "qqq_inr")):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for c in cols:
        color, ls, label = SERIES_STYLE[c]
        ax.plot(roll.index, roll[c], color=color, ls=ls, label=label)
    ax.axhline(0, color=AXIS, lw=1)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(pct))
    ax.set_title(f"Rolling {years}-year CAGR in INR (x-axis = end of each {years}-year window)")
    ax.legend(loc="upper left")
    return fig


def rolling_corr_chart(corr, months=36):
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(corr.index, corr, color=COLORS["voo"])
    ax.axhline(0, color=AXIS, lw=1)
    ax.set_ylim(-0.5, 1)
    ax.set_title(f"Rolling {months}-month correlation of monthly returns: "
                 "S&P 500 (INR) vs Nifty 50")
    return fig


def sip_chart(results):
    """results: {plan name: frame from sip.simulate}."""
    fig, ax = plt.subplots(figsize=(10, 5))
    first = next(iter(results.values()))
    ax.plot(first.index, first["invested"], color=INVESTED, ls=":", label="Amount invested")
    for name, res in results.items():
        ax.plot(res.index, res["value"], color=PLAN_COLORS[name], label=name)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lakh))
    ax.set_title("SIP of ₹10,000 a month: portfolio value")
    frame = {n: r["value"] for n, r in results.items()}
    frame["Amount invested"] = first["invested"]
    df = pd.DataFrame(frame)
    _end_labels(ax, df, list(df.columns), lakh)
    ax.legend(loc="upper left")
    return fig
