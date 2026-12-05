-- Cleaning and date alignment.
-- Input: raw_prices(date, ticker, close) loaded from the cached CSVs.
-- Parameters filled in by src/data.py: {start}, {end}.

-- 1. Drop empty or non-positive prices and duplicate dates.
CREATE OR REPLACE TABLE clean_prices AS
SELECT date, ticker, close
FROM (
    SELECT
        date, ticker, close,
        ROW_NUMBER() OVER (PARTITION BY ticker, date ORDER BY close) AS rn
    FROM raw_prices
    WHERE close IS NOT NULL AND close > 0 AND NOT isnan(close)
)
WHERE rn = 1;

-- 2. Remove bad ticks: prices far from the median of the 5 trading days
--    around them (more than 4% for FX, 25% for ETFs). Real moves, even in
--    March 2020, stay well inside these limits; Yahoo errors such as a
--    price at 1/10th of its level for two days do not.
CREATE OR REPLACE TABLE bad_ticks AS
WITH nearby AS (
    SELECT
        date, ticker, close,
        median(close) OVER (PARTITION BY ticker ORDER BY date
                            ROWS BETWEEN 2 PRECEDING AND 2 FOLLOWING) AS nearby_median
    FROM clean_prices
)
SELECT date, ticker, close, nearby_median, close / nearby_median - 1 AS deviation
FROM nearby
WHERE abs(close / nearby_median - 1) > CASE WHEN ticker = 'INR=X' THEN 0.04 ELSE 0.25 END;

DELETE FROM clean_prices
USING bad_ticks b
WHERE clean_prices.date = b.date AND clean_prices.ticker = b.ticker;

-- 3. Trading calendar: days when both the US and the Indian market traded.
--    US and Indian holidays differ, so a day missing in either market is dropped.
CREATE OR REPLACE TABLE calendar AS
SELECT date
FROM clean_prices
WHERE ticker IN ('VOO', 'QQQ', 'NIFTYBEES.NS')
  AND date BETWEEN DATE '{start}' AND DATE '{end}'
GROUP BY date
HAVING COUNT(DISTINCT ticker) = 3;

-- The analysis starts on the first calendar day that also has an FX rate
-- on or before it, so every series is available from day one.
DELETE FROM calendar
WHERE date < (
    SELECT MIN(c.date) FROM calendar c
    WHERE EXISTS (SELECT 1 FROM clean_prices p WHERE p.ticker = 'INR=X' AND p.date <= c.date)
);

-- 4. Price tables on the common calendar.
CREATE OR REPLACE TABLE us_prices AS
SELECT
    c.date,
    MAX(CASE WHEN p.ticker = 'VOO' THEN p.close END) AS voo_usd,
    MAX(CASE WHEN p.ticker = 'QQQ' THEN p.close END) AS qqq_usd
FROM calendar c
JOIN clean_prices p ON p.date = c.date AND p.ticker IN ('VOO', 'QQQ')
GROUP BY c.date;

CREATE OR REPLACE TABLE india_prices AS
SELECT c.date, p.close AS nifty_inr
FROM calendar c
JOIN clean_prices p ON p.date = c.date AND p.ticker = 'NIFTYBEES.NS';

-- 5. FX on the same calendar. Only FX is forward-filled: an ASOF join takes
--    the latest rate on or before each date.
CREATE OR REPLACE TABLE fx_daily AS
SELECT
    c.date,
    fx.close AS usdinr,
    fx.date <> c.date AS fx_filled
FROM calendar c
ASOF LEFT JOIN (SELECT date, close FROM clean_prices WHERE ticker = 'INR=X') fx
    ON c.date >= fx.date;
