"""US vs India investing dashboard. Run: .venv/bin/streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import analysis, sip  # noqa: E402
from src.data import connect  # noqa: E402
from src.plots import COLORS, INVESTED  # noqa: E402

st.set_page_config(page_title="US vs India investing", layout="wide")


def inr(x):
    """Rupees with Indian digit grouping, e.g. 18,00,000."""
    s = f"{x:,.0f}".replace(",", "")
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join([head] + groups + [tail] if head else groups + [tail])


@st.cache_data
def get_prices():
    return analysis.load_prices(connect())


prices = get_prices()
first_day, last_day = prices.index[0].date(), prices.index[-1].date()

st.title("US vs India investing, from an Indian investor's point of view")
st.caption(f"Adjusted ETF prices (dividends included), {first_day:%d %b %Y} to "
           f"{last_day:%d %b %Y}. US funds converted to rupees at the daily USD/INR rate. "
           "Educational analysis, not investment advice.")

c1, c2, c3, c4 = st.columns([1.2, 1, 1.4, 1])
start = c1.date_input("Start date", value=first_day, min_value=first_day,
                      max_value=(prices.index[-1] - pd.DateOffset(years=1)).date())
amount = c2.number_input("SIP amount per month (₹)", min_value=500, max_value=1_000_000,
                         value=10_000, step=500)
india_pct = c3.slider("India share of each SIP (%)", 0, 100, 70, step=5)
us_fund = c4.radio("US fund", ["S&P 500 (VOO)", "Nasdaq-100 (QQQ)"], horizontal=False)
fx_cost = st.checkbox("Apply a one-time 1% FX/transfer cost on money sent to the US")

us_col = "voo_inr" if us_fund.startswith("S&P") else "qqq_inr"
us_name = "S&P 500" if us_col == "voo_inr" else "Nasdaq-100"
us_color = COLORS["voo"] if us_col == "voo_inr" else COLORS["qqq"]
cost = 0.01 if fx_cost else 0.0
start_ts = pd.Timestamp(start)

mix_name = f"Your mix: {india_pct}% India / {100 - india_pct}% US"
plans = {
    "100% India": ({"nifty_inr": 1.0}, COLORS["nifty"]),
    f"100% US ({us_name})": ({us_col: 1.0}, us_color),
}
if 0 < india_pct < 100:
    plans[mix_name] = ({"nifty_inr": india_pct / 100, us_col: 1 - india_pct / 100},
                       COLORS["mix"])

results = {name: sip.simulate(prices, w, amount, start_ts, cost)
           for name, (w, _) in plans.items()}

# growth chart
fig = go.Figure()
any_res = next(iter(results.values()))
# plot in lakh so the axis reads the way Indian investors count; hover shows full rupees
fig.add_trace(go.Scatter(x=any_res.index, y=any_res["invested"] / 1e5, name="Amount invested",
                         customdata=any_res["invested"],
                         line=dict(color=INVESTED, dash="dot", width=2),
                         hovertemplate="₹%{customdata:,.0f}"))
for name, res in results.items():
    fig.add_trace(go.Scatter(x=res.index, y=res["value"] / 1e5, name=name,
                             customdata=res["value"],
                             line=dict(color=plans[name][1], width=2),
                             hovertemplate="₹%{customdata:,.0f}"))
fig.update_layout(
    title=f"SIP of {inr(amount)} a month from {start:%b %Y}: portfolio value",
    hovermode="x unified", height=460, margin=dict(l=10, r=10, t=50, b=10),
    yaxis=dict(title="Value (₹ lakh)", tickprefix="₹", ticksuffix="L", gridcolor="#e7e7e7"),
    xaxis=dict(gridcolor="#e7e7e7"), plot_bgcolor="white",
    legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0),
)
st.plotly_chart(fig, use_container_width=True)

# key numbers
rows = []
window = prices.loc[start_ts:]
years = analysis.years_between(window.index[0], window.index[-1])
for name, res in results.items():
    weights = plans[name][0]
    lump = sum(w * window[c].iloc[-1] / window[c].iloc[0]
               * (1 - cost if c in sip.US_SERIES else 1) for c, w in weights.items())
    rows.append({
        "Plan": name,
        "Total invested": inr(res["invested"].iloc[-1]),
        "Final value": inr(res["value"].iloc[-1]),
        "SIP XIRR": f"{sip.sip_xirr(res):.1%}",
        "Volatility (yearly)": f"{analysis.annual_volatility(res['index']):.1%}",
        "Max drawdown": f"{analysis.max_drawdown(res['index'])['max_drawdown']:.1%}",
        "Lump-sum CAGR": f"{lump ** (1 / years) - 1:.1%}",
    })
st.subheader("Key numbers")
st.table(pd.DataFrame(rows).set_index("Plan"))
st.caption("XIRR is the yearly return on the SIP cash flows. Volatility and max drawdown "
           "are measured on the SIP's unit value, so new money does not hide falls. "
           "Lump-sum CAGR is for a single investment on the start date, split the same way "
           "and not rebalanced. Taxes, expense ratios and LRS/TCS rules are not modelled.")

split = analysis.currency_split(window, "voo" if us_col == "voo_inr" else "qqq")
st.markdown(
    f"**Currency effect:** from {start:%b %Y}, USD/INR moved from "
    f"{split['usdinr_start']:.2f} to {split['usdinr_end']:.2f} "
    f"({split['fx_cagr']:.1%} a year). {us_name} returned {split['usd_cagr']:.1%} a year in "
    f"USD and {split['inr_cagr']:.1%} a year in INR, so about "
    f"{split['currency_share']:.0%} of its rupee return came from the rupee weakening."
)
