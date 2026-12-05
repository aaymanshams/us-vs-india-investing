-- Daily and monthly returns for every series, using window functions.

-- Long format: one row per date and series.
CREATE OR REPLACE TABLE levels AS
SELECT date, series, value
FROM prices
UNPIVOT (value FOR series IN (voo_usd, qqq_usd, voo_inr, qqq_inr, nifty_inr, usdinr));

CREATE OR REPLACE TABLE daily_returns AS
SELECT
    date,
    series,
    value,
    value / LAG(value) OVER (PARTITION BY series ORDER BY date) - 1 AS ret
FROM levels
ORDER BY series, date;

-- Month-end value = last trading day of the month in the common calendar.
-- The first row of each series keeps the starting value so the first
-- month's return is measured from the start date.
CREATE OR REPLACE TABLE monthly_returns AS
WITH month_end AS (
    SELECT
        date_trunc('month', date) AS month,
        series,
        arg_max(date, date) AS date,
        arg_max(value, date) AS value
    FROM levels
    GROUP BY 1, 2
),
start_row AS (
    SELECT date_trunc('month', date) - INTERVAL 1 MONTH AS month, series, date, value
    FROM levels
    WHERE date = (SELECT MIN(date) FROM levels)
)
SELECT
    month,
    series,
    date,
    value,
    value / LAG(value) OVER (PARTITION BY series ORDER BY month) - 1 AS ret
FROM (SELECT * FROM start_row UNION ALL SELECT * FROM month_end)
ORDER BY series, month;
