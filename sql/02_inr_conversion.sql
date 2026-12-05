-- Convert US prices to rupees: INR price = USD price x USD/INR rate on the same date.
CREATE OR REPLACE TABLE prices AS
SELECT
    u.date,
    u.voo_usd,
    u.qqq_usd,
    u.voo_usd * f.usdinr AS voo_inr,
    u.qqq_usd * f.usdinr AS qqq_inr,
    i.nifty_inr,
    f.usdinr
FROM us_prices u
JOIN india_prices i ON i.date = u.date
JOIN fx_daily f ON f.date = u.date
ORDER BY u.date;
