import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Data Definitions -------------------------------------------------
# ---------------------------------------------------------------------------

# Cumulative total-return data that matter for the ground-truth answer
TOTAL_RETURN_DATA = {
    "DISCA": {
        "2012-12-31": 100.00,
        "2013-12-31": 139.42,
        "2014-12-31": 106.23,
        "2015-12-31": 82.27,
        "2016-12-31": 84.53,
        "2017-12-31": 69.01,
    },
    "DISCB": {
        "2012-12-31": 100.00,
        "2013-12-31": 144.61,
        "2014-12-31": 116.45,
        "2015-12-31": 85.03,
        "2016-12-31": 91.70,
        "2017-12-31": 78.01,
    },
    "DISCK": {
        "2012-12-31": 100.00,
        "2013-12-31": 143.35,
        "2014-12-31": 115.28,
        "2015-12-31": 86.22,
        "2016-12-31": 91.56,
        "2017-12-31": 72.38,
    },
    "SP500": {
        "2012-12-31": 100.00,
        "2013-12-31": 129.60,
        "2014-12-31": 144.36,
        "2015-12-31": 143.31,
        "2016-12-31": 156.98,
        "2017-12-31": 187.47,
    },
    "PEERGRP": {
        "2012-12-31": 100.00,
        "2013-12-31": 163.16,
        "2014-12-31": 186.87,
        "2015-12-31": 180.10,
        "2016-12-31": 200.65,
        "2017-12-31": 208.79,
    },
}

# A couple of completely irrelevant tickers with random looking data to make
# the DB noisier and therefore harder to navigate for agents that do not plan.
random.seed(42)
DECOY_TICKERS = {}
for tkr in ["XYZCO", "ACME", "FOOBAR"]:
    base = 100 + random.uniform(-10, 10)
    DECOY_TICKERS[tkr] = {}
    for year in range(2012, 2018):
        date = f"{year}-12-31"
        # pseudo-random walk
        base *= random.uniform(0.8, 1.2)
        DECOY_TICKERS[tkr][date] = round(base, 2)

# Merge real and decoy data into one structure the loader can iterate over
ALL_TICKERS = {**TOTAL_RETURN_DATA, **DECOY_TICKERS}

# ---------------------------------------------------------------------------
# Database Builder -----------------------------------------------------------
# ---------------------------------------------------------------------------

def build_database(path: str) -> None:
    """Create / overwrite an SQLite DB at *path* with a richer schema.

    Schema overview:
        companies              – master list of ticker symbols and meta data
        return_metrics         – point-in-time numeric metrics such as
                                 cumulative total return, dividend yield, etc.
        calendar_dim           – helper date dimension (decoy, not actually
                                 needed to solve the task)
    The required information to answer the task lives in return_metrics where
    metric_type = 'TOTAL_RETURN'.
    """

    # Make sure the parent directory exists so sqlite can create the file.
    Path(path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing tables so re-running the generator is idempotent.
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS calendar_dim;
        DROP TABLE IF EXISTS return_metrics;
        DROP TABLE IF EXISTS companies;
        """
    )

    # ------------------------------------------------------------------
    # Create tables.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol          TEXT NOT NULL UNIQUE,
            series_letter   TEXT,               -- e.g. 'A', 'B', 'C'
            company_name    TEXT                -- free-form description
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE return_metrics (
            company_id      INTEGER NOT NULL,
            date            TEXT    NOT NULL,   -- ISO: YYYY-MM-DD
            metric_type     TEXT    NOT NULL,   -- 'TOTAL_RETURN', 'DIVIDEND', etc.
            value           REAL    NOT NULL,
            PRIMARY KEY (company_id, date, metric_type),
            FOREIGN KEY(company_id) REFERENCES companies(id)
        )
        """
    )

    # A date dimension table that is *not* required to get the answer but adds
    # complexity.
    cur.execute(
        """
        CREATE TABLE calendar_dim (
            date            TEXT PRIMARY KEY,
            year            INTEGER,
            quarter         INTEGER,
            month           INTEGER,
            is_year_end     INTEGER
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate calendar_dim (only the dates that appear in our data).
    # ------------------------------------------------------------------
    unique_dates = {d for series in ALL_TICKERS.values() for d in series.keys()}
    for dt in sorted(unique_dates):
        year, month, day = map(int, dt.split("-"))
        quarter = (month - 1) // 3 + 1
        cur.execute(
            "INSERT INTO calendar_dim (date, year, quarter, month, is_year_end) VALUES (?, ?, ?, ?, ?)",
            (dt, year, quarter, month, 1 if month == 12 and day == 31 else 0),
        )

    # ------------------------------------------------------------------
    # Populate companies.
    # ------------------------------------------------------------------
    series_letter_map = {"DISCA": "A", "DISCB": "B", "DISCK": "C"}
    company_id_map = {}
    for symbol in ALL_TICKERS.keys():
        letter = series_letter_map.get(symbol)
        cur.execute(
            "INSERT INTO companies (symbol, series_letter, company_name) VALUES (?, ?, ?)",
            (symbol, letter, f"Synthetic Company – {symbol}"),
        )
        company_id_map[symbol] = cur.lastrowid

    # ------------------------------------------------------------------
    # Populate return_metrics: TOTAL_RETURN plus some distracting metrics.
    # ------------------------------------------------------------------
    for symbol, date_values in ALL_TICKERS.items():
        cid = company_id_map[symbol]
        for date_str, total_ret in date_values.items():
            # Insert the *relevant* metric.
            cur.execute(
                "INSERT INTO return_metrics (company_id, date, metric_type, value) VALUES (?, ?, 'TOTAL_RETURN', ?)",
                (cid, date_str, total_ret),
            )
            # Insert a decoy metric that an agent might confuse with the real one.
            div_yield = round(random.uniform(0.5, 4.0), 2)
            cur.execute(
                "INSERT INTO return_metrics (company_id, date, metric_type, value) VALUES (?, ?, 'DIVIDEND_YIELD', ?)",
                (cid, date_str, div_yield),
            )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI Entrypoint -------------------------------------------------------------
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic DB created at {args.output}")


if __name__ == "__main__":
    main()
