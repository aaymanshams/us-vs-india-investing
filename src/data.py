"""Download prices with yfinance, cache them, and build the DuckDB database.

Run from the project root:  python -m src.data          (use cache)
                            python -m src.data --refresh
"""
import logging
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "prices.duckdb"
SQL_DIR = ROOT / "sql"
LOG_PATH = ROOT / "reports" / "cleaning_log.txt"

TICKERS = {"VOO": "voo", "QQQ": "qqq", "NIFTYBEES.NS": "niftybees", "INR=X": "usdinr"}
START = "2011-01-01"
END = "2025-12-31"
# download from a bit earlier so the first day of 2011 has an FX value to fill from
DOWNLOAD_START = "2010-12-01"
DOWNLOAD_END = "2026-01-01"

log = logging.getLogger("data")


def download(ticker, refresh=False):
    """Adjusted daily close for one ticker, cached as data/raw/<name>.csv."""
    path = RAW_DIR / f"{TICKERS[ticker]}.csv"
    if path.exists() and not refresh:
        return pd.read_csv(path, parse_dates=["date"])

    import yfinance as yf

    # auto_adjust=True: Close is adjusted for splits and dividends
    hist = yf.Ticker(ticker).history(start=DOWNLOAD_START, end=DOWNLOAD_END,
                                     auto_adjust=True)
    if hist.empty:
        raise RuntimeError(f"yfinance returned no data for {ticker}")
    df = pd.DataFrame({
        # yfinance gives local exchange time; keep only the calendar date
        "date": pd.to_datetime(hist.index.tz_localize(None).date),
        "close": hist["Close"].to_numpy(),
    })
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    log.info("downloaded %s: %d rows", ticker, len(df))
    return df


def load_raw(refresh=False):
    frames = []
    for ticker in TICKERS:
        df = download(ticker, refresh)
        df["ticker"] = ticker
        frames.append(df[["date", "ticker", "close"]])
    return pd.concat(frames, ignore_index=True)


def run_sql_files(con):
    for path in sorted(SQL_DIR.glob("*.sql")):
        con.execute(path.read_text().format(start=START, end=END))


def cleaning_report(con, raw):
    """Summarise what the cleaning step removed or filled."""
    lines = []
    window = raw[(raw["date"] >= START) & (raw["date"] <= END)]
    first, last, n_days = con.execute(
        "SELECT MIN(date), MAX(date), COUNT(*) FROM calendar").fetchone()
    lines.append(f"Analysis window: {first} to {last}, {n_days} common trading days")

    for ticker in TICKERS:
        rows = window[window["ticker"] == ticker]
        n_bad = rows["close"].isna().sum() + (rows["close"] <= 0).sum()
        n_dups = rows["date"].duplicated().sum()
        lines.append(f"{ticker}: {len(rows)} raw rows in window, "
                     f"{n_bad} empty/invalid, {n_dups} duplicate dates")

    for ticker in ["VOO", "QQQ", "NIFTYBEES.NS"]:
        n_dropped = con.execute("""
            SELECT COUNT(*) FROM clean_prices
            WHERE ticker = ? AND date BETWEEN ? AND ?
              AND date NOT IN (SELECT date FROM calendar)
        """, [ticker, first, last]).fetchone()[0]
        lines.append(f"{ticker}: {n_dropped} days dropped because the other market was closed")

    bad = con.execute("SELECT date, ticker, close, nearby_median, deviation FROM bad_ticks "
                      "ORDER BY date").df()
    lines.append(f"Bad ticks removed (far from the 5-day median): {len(bad)}")
    for row in bad.itertuples():
        lines.append(f"  {row.date:%Y-%m-%d} {row.ticker} close={row.close:.3f} "
                     f"vs nearby median {row.nearby_median:.3f} ({row.deviation:+.1%})")

    n_filled = con.execute("SELECT COUNT(*) FROM fx_daily WHERE fx_filled").fetchone()[0]
    lines.append(f"USD/INR forward-filled on {n_filled} of {n_days} days "
                 "(no FX quote that day)")

    n_nulls = con.execute("""
        SELECT COUNT(*) FROM us_prices u
        JOIN india_prices i USING (date) JOIN fx_daily f USING (date)
        WHERE voo_usd IS NULL OR qqq_usd IS NULL OR nifty_inr IS NULL OR usdinr IS NULL
    """).fetchone()[0]
    lines.append(f"Missing values after alignment: {n_nulls}")

    # large real moves are kept, but listed so they can be checked by hand
    big = con.execute("""
        SELECT date, ticker, close / LAG(close) OVER (PARTITION BY ticker ORDER BY date) - 1 AS move
        FROM clean_prices WHERE date BETWEEN ? AND ?
        QUALIFY abs(move) > CASE WHEN ticker = 'INR=X' THEN 0.03 ELSE 0.08 END
        ORDER BY date
    """, [first, last]).df()
    lines.append(f"Large one-day moves kept (FX > 3%, ETF > 8%): {len(big)}")
    for row in big.itertuples():
        lines.append(f"  {row.date:%Y-%m-%d} {row.ticker} {row.move:+.1%}")
    return lines


def build(refresh=False):
    raw = load_raw(refresh)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE OR REPLACE TABLE raw_prices AS "
                "SELECT CAST(date AS DATE) AS date, ticker, close FROM raw")
    run_sql_files(con)

    lines = cleaning_report(con, raw)
    for line in lines:
        log.info(line)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text("\n".join(lines) + "\n")
    con.close()


def connect():
    """Read-only connection to the built database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"{DB_PATH} not found. Run ./run.sh first.")
    return duckdb.connect(str(DB_PATH), read_only=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    build(refresh="--refresh" in sys.argv)
