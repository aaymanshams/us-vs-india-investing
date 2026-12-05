# Findings: US vs Indian index funds for an Indian investor, 2011-2025

Period: 3 Jan 2011 to 31 Dec 2025. Funds: NIFTYBEES (Nifty 50), VOO (S&P 500) and QQQ
(Nasdaq-100), using adjusted prices so dividends are included. US funds are measured in rupees.

## 1. The US funds grew much more, even in rupees

₹1 lakh in the Nifty 50 ETF grew to ₹4.75 lakh (11.0% a year), in the S&P 500 to ₹14.1 lakh
(19.3%) and in the Nasdaq-100 to ₹25.4 lakh (24.1%). A ₹10,000 monthly SIP (₹18 lakh invested)
ended at ₹53.7 lakh for 100% India, ₹87.1 lakh for 100% S&P 500 and ₹63.7 lakh for 70/30
India/US. The XIRRs were 13.4%, 18.9% and 15.4%.

## 2. About a quarter of the US return came from the rupee falling

USD/INR went from 44.8 to 89.8, 4.7% a year. The S&P 500 returned 13.9% a year in dollars and
19.3% in rupees. In log terms, 26% of the rupee return came from currency (21% for QQQ). Even
without the currency effect, the S&P 500 (13.9%) beat the Nifty (11.0%).

## 3. The US was not riskier in rupees

Volatility from monthly returns was 16.0% for the Nifty, 13.7% for the S&P 500 in rupees and
16.5% for the Nasdaq-100. The S&P 500's worst rupee year was 2022 (-8.9%), because USD/INR rose
11% while US stocks fell 18%. In the Covid crash the Nifty fell 35.4% and took 228 days from the
bottom to recover; the S&P 500 in rupees fell 30.3% and took 74 days.

## 4. India won some 3-year stretches, rarely 5-year ones

The S&P 500 beat the Nifty in 79% of rolling 3-year windows and 93% of 5-year windows, with a
median lead of about 4 points a year. India led by up to 10 points a year in the 3-year windows
ending March 2023 to January 2024, which started near the Covid low.

## 5. Mixing the two lowered risk

The monthly correlation between the S&P 500 in rupees and the Nifty was 0.27, so a 70/30 mix had
12.9% volatility, lower than either fund alone. A one-time 1% FX cost changes little: S&P 500 CAGR
goes from 19.3% to 19.2%, and the US SIP from ₹87.1 lakh to ₹86.2 lakh.

## Limitations

- Taxes are not modelled; Indian ETFs, foreign ETFs and US dividends (25% withholding) are taxed
  differently.
- Past returns do not predict future ones. The period began with a bad year for India and
  included a strong decade for US tech.
- LRS limits, TCS and ETF tracking error are not covered. A few bad Yahoo ticks were removed
  (see `cleaning_log.txt`).

Educational analysis, not investment advice.
