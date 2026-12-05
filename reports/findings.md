# Findings: US vs Indian index funds for an Indian investor, 2011-2025

Period: 3 Jan 2011 to 31 Dec 2025. Funds: NIFTYBEES (Nifty 50), VOO (S&P 500) and QQQ
(Nasdaq-100), using adjusted prices so dividends are included. US funds are measured in rupees.

## 1. The US funds grew much more, even in rupees

₹1 lakh put in the Nifty 50 ETF on the first day grew to ₹4.75 lakh (11.0% a year). The same
₹1 lakh in the S&P 500 grew to ₹14.1 lakh (19.3% a year), and in the Nasdaq-100 to ₹25.4 lakh
(24.1% a year). For SIPs of ₹10,000 a month (₹18 lakh invested), the final value was
₹53.7 lakh for 100% India, ₹87.1 lakh for 100% S&P 500 and ₹63.7 lakh for a 70/30 India/US
split. The XIRRs were 13.4%, 18.9% and 15.4%.

## 2. About a quarter of the US return came from the rupee falling

USD/INR went from 44.8 to 89.8, a rise of 4.7% a year. The S&P 500 returned
13.9% a year in dollars, which became 19.3% a year in rupees. Measured in log terms, 26% of the
rupee return came from currency and 74% from the market itself (21% from currency for QQQ).
Even with no currency effect at all, the S&P 500 (13.9%) still beat the Nifty (11.0%).

## 3. The US was not riskier in rupees

Volatility from monthly returns was 16.0% for the Nifty, 13.7% for the S&P 500 in rupees and
16.5% for the Nasdaq-100. The worst year for the Nifty was 2011 (-24.4%). For the S&P 500 in
rupees it was 2022 (-8.9%), because USD/INR rose 11% that year while US stocks fell 18%. In
the Covid crash the Nifty fell 35.4% and took 228 days from the bottom to get back to its February high. The
S&P 500 in rupees fell 30.3% and took 74 days.

## 4. India won in some 3-year stretches, rarely over 5 years

The S&P 500 beat the Nifty in 79% of rolling 3-year windows and 93% of rolling 5-year windows.
The median lead was about 4 percentage points a year. India clearly won in the 3-year
windows ending from March 2023 to January 2024, which started near the Covid low. In those
windows India led by up to 10 points a year.

## 5. Mixing the two lowered risk

The monthly correlation between the S&P 500 in rupees and the Nifty was only 0.27. A 70/30 mix
had 12.9% volatility, lower than either fund alone. A one-time 1% FX cost on US money changes
almost nothing: S&P 500 CAGR goes from 19.3% to 19.2%, and the US SIP from ₹87.1 lakh to
₹86.2 lakh.

## Limitations

- Taxes are not modelled. Foreign ETFs, Indian ETFs and US dividends (25% US withholding) are
  taxed differently, which can change the gap.
- Past returns do not predict future returns. This period started with a bad year for India
  and included a strong decade for US tech.
- ETF prices include tracking error and fees. Yahoo data had a few bad ticks, which were
  removed (see `cleaning_log.txt`).
- LRS limits and TCS on remittances are not covered.

Educational analysis, not investment advice.
