# us-vs-india-investing

Educational analysis, not investment advice.

## Question

For an Indian investor, how did US index funds (S&P 500 and Nasdaq-100) compare with the
Nifty 50 from 2011 to December 2025, once everything is measured in rupees? How much of the US
return came from the rupee getting weaker? And did mixing the two help?

## Data

All data is free, from Yahoo Finance via [yfinance](https://github.com/ranaroussi/yfinance):

| Series | Ticker | Currency |
|---|---|---|
| S&P 500 ETF | VOO | USD |
| Nasdaq-100 ETF | QQQ | USD |
| Nifty 50 ETF | NIFTYBEES.NS | INR |
| USD/INR rate | INR=X | INR per USD |

- Prices are **adjusted closes** (`auto_adjust=True`), so dividends and splits are included.
- The period runs from 3 Jan 2011, the first day in 2011 when all four series have data, to
  31 Dec 2025.
- Raw downloads are cached in `data/raw/`, which is git-ignored.

### Cleaning

The cleaning steps are in `sql/01_clean.sql`, and what was removed is written to
[reports/cleaning_log.txt](reports/cleaning_log.txt).

- **Holidays:** a day is kept only if both the US and Indian markets were open. That keeps
  3,580 days. Dropped: 190 US-only days and 115 India-only days.
- **Bad ticks:** prices far from the median of the five surrounding days are removed. There
  were four:
  - two USD/INR quotes in January 2012
  - two days in December 2019 when Yahoo showed NIFTYBEES at 1/10th of its price
- **FX gaps:** USD/INR is the only series that is forward-filled (8 days), using an ASOF join.

### SQL steps
- `sql/02_inr_conversion.sql`: US price in INR = USD price × USD/INR on the same date.
- `sql/03_returns.sql`: daily and month-end returns for every series, using `LAG()` window
  functions.

## How to run

```bash
./run.sh
```

This script:
1. creates `.venv` and installs `requirements.txt`
2. downloads the data (or uses the cache)
3. builds `data/prices.duckdb`
4. runs `notebooks/analysis.ipynb` end to end, which saves charts to `figures/`
5. runs the tests

Use `./run.sh --refresh` to download the data again.

To start the dashboard:

```bash
.venv/bin/streamlit run app/streamlit_app.py
```

## Layout

```
sql/        cleaning, INR conversion, returns (DuckDB)
src/        data.py (download + build), analysis.py, sip.py, plots.py
notebooks/  analysis.ipynb, answers the seven questions
figures/    charts saved by the notebook
app/        streamlit_app.py
reports/    findings.md, cleaning_log.txt
tests/      alignment, INR conversion, SIP totals, XIRR
```

## Key numbers (3 Jan 2011 to 31 Dec 2025)

₹1 lakh invested on the first day:

| Option | Final value | CAGR | Max drawdown | Volatility |
|---|---|---|---|---|
| Nifty 50 (NIFTYBEES), INR | ₹4.75 lakh | 11.0% | -36.3% | 16.0% |
| S&P 500 (VOO), INR | ₹14.12 lakh | 19.3% | -30.3% | 13.7% |
| Nasdaq-100 (QQQ), INR | ₹25.36 lakh | 24.1% | -30.3% | 16.5% |
| S&P 500 (VOO), USD (no FX effect) | $15,731 | 13.9% | -34.0% | 14.1% |
| Nasdaq-100 (QQQ), USD (no FX effect) | $28,253 | 18.5% | -35.1% | 16.9% |

₹10,000 SIP every month (180 instalments, ₹18 lakh invested):

| Plan | Final value | XIRR | Volatility | Max drawdown |
|---|---|---|---|---|
| 100% India | ₹53.66 lakh | 13.4% | 16.0% | -36.3% |
| 100% US (S&P 500) | ₹87.10 lakh | 18.9% | 13.7% | -30.3% |
| 70% India / 30% US | ₹63.70 lakh | 15.4% | 12.5% | -33.4% |

Other results:
- **Currency:** USD/INR went from 44.82 to 89.77, a rise of 4.7% a year. 26% of the S&P 500's
  rupee return (in log terms) came from that, and 21% for QQQ.
- **Rolling returns:** the S&P 500 in INR beat the Nifty in 79% of rolling 3-year windows and
  93% of rolling 5-year windows. India clearly led only in the 3-year windows ending March
  2023 to January 2024, by up to 10 points a year.
- **Correlation:** the monthly correlation between the S&P 500 in INR and the Nifty was 0.27.
  A 70/30 mix rebalanced monthly had 12.9% volatility, lower than either fund on its own.
- **Costs:** a one-time 1% FX/transfer cost on US money lowers the S&P 500 CAGR from 19.3% to
  19.2%, and the US SIP from ₹87.10 to ₹86.23 lakh. The conclusion does not change.

The full write-up is in [reports/findings.md](reports/findings.md).

## Method notes

- **"USD" rows:** these show the rupees converted at the start date and grown at the dollar
  return, i.e. as if USD/INR had never moved.
- **Currency split:** (1 + INR return) = (1 + USD return) × (1 + FX change). Taking logs makes
  the two parts add up exactly.
- **Volatility:** uses monthly returns. The US market closes after the Indian market and after
  Yahoo's FX quote, so daily INR returns of US funds mix two different days.
- **SIP:**
  - Each SIP buys on the first trading day of the month at that day's close.
  - The 70/30 plan splits every instalment and is never rebalanced.
  - SIP volatility and drawdown are measured on a time-weighted unit value, so new money
    does not hide falls.
- **XIRR:** solved by bisection.

## Screenshots

Dashboard: start date, SIP amount, India/US mix and the US fund can be changed.

![Dashboard chart](docs/screenshots/dashboard_chart.png)
![Dashboard key numbers](docs/screenshots/dashboard_table.png)

Charts from the notebook:

![Growth of 1 lakh](figures/01_growth_of_1_lakh.png)
![Currency split by year](figures/02_currency_split_by_year.png)
![SIP value](figures/07_sip_value.png)
![Rolling 5-year CAGR](figures/05_rolling_5y_cagr.png)

## Limitations

- **Taxes:** not modelled. Indian and foreign ETFs are taxed differently, and US dividends
  lose 25% to US withholding tax.
- **The future:** past returns do not predict future returns. The period starts with a bad
  year for India (2011) and includes a strong decade for US tech.
- **ETF data:** prices include tracking error and expense ratios. Yahoo data has occasional
  errors; the ones found are listed in the cleaning log.
- **Remittance rules:** LRS limits and TCS on foreign remittances are not covered.

Educational analysis, not investment advice.
