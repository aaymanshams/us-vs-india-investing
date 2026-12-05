import duckdb
import numpy as np
import pandas as pd
import pytest

from src import data, sip


def synthetic_db():
    """Small database where the two markets have different holidays and FX has gaps."""
    days = pd.bdate_range("2015-01-01", "2015-03-31")
    us_days = days.drop([pd.Timestamp("2015-01-19"), pd.Timestamp("2015-02-16")])
    india_days = days.drop([pd.Timestamp("2015-01-26"), pd.Timestamp("2015-02-17")])
    fx_days = days.drop([pd.Timestamp("2015-01-02"), pd.Timestamp("2015-03-02")])
    rows = []
    for ticker, dates, start in [("VOO", us_days, 200), ("QQQ", us_days, 100),
                                 ("NIFTYBEES.NS", india_days, 90), ("INR=X", fx_days, 62)]:
        for i, d in enumerate(dates):
            rows.append((d, ticker, start * (1 + 0.001 * i)))
    raw = pd.DataFrame(rows, columns=["date", "ticker", "close"])
    con = duckdb.connect()
    con.execute("CREATE TABLE raw_prices AS SELECT CAST(date AS DATE) AS date, ticker, close FROM raw")
    data.run_sql_files(con)
    return con, us_days, india_days


def test_no_nans_after_alignment_synthetic():
    con, us_days, india_days = synthetic_db()
    prices = con.execute("SELECT * FROM prices").df()
    assert not prices.isna().any().any()
    # only days when both markets were open are kept
    expected = set(us_days.intersection(india_days).date)
    assert set(pd.to_datetime(prices["date"]).dt.date) == expected
    # 2015-03-02 has no FX quote, so it uses the rate from the previous day
    filled = con.execute("SELECT fx_filled FROM fx_daily WHERE date = '2015-03-02'").fetchone()
    assert filled[0]


def test_inr_conversion_synthetic():
    con, _, _ = synthetic_db()
    row = con.execute("SELECT voo_usd, usdinr, voo_inr, qqq_usd, qqq_inr FROM prices "
                      "WHERE date = '2015-02-10'").fetchone()
    voo_usd, usdinr, voo_inr, qqq_usd, qqq_inr = row
    assert voo_inr == pytest.approx(voo_usd * usdinr)
    assert qqq_inr == pytest.approx(qqq_usd * usdinr)


needs_db = pytest.mark.skipif(not data.DB_PATH.exists(), reason="run ./run.sh first")


@needs_db
def test_no_nans_after_alignment_real():
    con = data.connect()
    prices = con.execute("SELECT * FROM prices").df()
    assert len(prices) > 3000
    assert not prices.isna().any().any()


@needs_db
def test_inr_conversion_real_sample_date():
    # check against the raw cached files, not the database's own tables
    day = pd.Timestamp("2020-03-23")
    voo = pd.read_csv(data.RAW_DIR / "voo.csv", parse_dates=["date"]).set_index("date")
    fx = pd.read_csv(data.RAW_DIR / "usdinr.csv", parse_dates=["date"]).set_index("date")
    expected = voo.loc[day, "close"] * fx.loc[:day, "close"].iloc[-1]
    con = data.connect()
    got = con.execute("SELECT voo_inr FROM prices WHERE date = ?", [day.date()]).fetchone()[0]
    assert got == pytest.approx(expected, rel=1e-9)


def test_sip_total_invested():
    dates = pd.bdate_range("2020-01-01", "2021-12-31")
    prices = pd.DataFrame({"nifty_inr": np.linspace(100, 150, len(dates)),
                           "voo_inr": np.linspace(300, 420, len(dates))}, index=dates)
    for weights in sip.PLANS.values():
        res = sip.simulate(prices, weights, amount=10_000)
        assert (res["flow"] > 0).sum() == 24
        assert res["invested"].iloc[-1] == 24 * 10_000


def test_sip_cost_reduces_us_value_only():
    dates = pd.bdate_range("2020-01-01", "2020-12-31")
    prices = pd.DataFrame({"nifty_inr": 100.0, "voo_inr": 100.0}, index=dates)
    weights = {"nifty_inr": 0.7, "voo_inr": 0.3}
    res = sip.simulate(prices, weights, amount=10_000, us_cost=0.01)
    # flat prices: value = invested minus 1% of the US part
    assert res["value"].iloc[-1] == pytest.approx(120_000 - 0.01 * 0.3 * 120_000)


def test_xirr_simple_case():
    rate = sip.xirr(["2020-01-01", "2020-12-31"], [-100, 110])
    assert rate == pytest.approx(0.10, abs=1e-3)
