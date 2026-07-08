import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
===================================
Augmented version of the synthetic database generator.  It introduces extra
(relatively noisy) tables and rows so that an agent has to perform multiple
steps – and potentially walk past red-herrings – to arrive at the correct
answer (average employee-share purchase price for 2012).

Fixes applied in this revision
------------------------------
• populate_decoy_prices(): the SQL statement previously listed four column
  names but supplied five positional parameters, resulting in
  `sqlite3.OperationalError: 5 values for 4 columns`.  The statement has been
  corrected so that **five** column names are explicitly listed and five values
  are supplied.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS years (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS purchase_periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS share_purchases (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id    INTEGER NOT NULL,
            period_id  INTEGER NOT NULL,
            price      REAL    NOT NULL,
            volume_mn  REAL    NOT NULL,
            source     TEXT,
            FOREIGN KEY (year_id)   REFERENCES years(id),
            FOREIGN KEY (period_id) REFERENCES purchase_periods(id)
        );

        -- Distraction tables ------------------------------------------------
        CREATE TABLE IF NOT EXISTS stock_volatility (
            year_id       INTEGER PRIMARY KEY,
            expected_vol  REAL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );

        CREATE TABLE IF NOT EXISTS pension_expenses (
            year_id     INTEGER PRIMARY KEY,
            expense_mn  REAL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )
    conn.commit()


def insert_reference_data(conn: sqlite3.Connection):
    """Populate static dimension tables: years, purchase_periods."""
    cur = conn.cursor()

    # Insert a range of years (2010-2017) – 2011-2013 are the only ones needed
    years = list(range(2010, 2018))
    cur.executemany("INSERT OR IGNORE INTO years(year) VALUES (?);", [(y,) for y in years])

    periods = [
        ("H1", "First purchase period: Oct–Mar"),
        ("H2", "Second purchase period: Apr–Sep"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO purchase_periods(code, description) VALUES (?, ?);",
        periods,
    )

    conn.commit()


def _get_year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM years WHERE year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Year {year} not found in table years.")
    return row[0]


def _get_period_id(cur: sqlite3.Cursor, code: str) -> int:
    cur.execute("SELECT id FROM purchase_periods WHERE code = ?;", (code,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Period code {code} not found in table purchase_periods.")
    return row[0]


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def populate_core_prices(conn: sqlite3.Connection):
    """Insert the canonical share-purchase prices quoted in the scenario."""
    cur = conn.cursor()

    scenario_prices = {
        2013: {"H1": 43.02, "H2": 50.47},
        2012: {"H1": 34.52, "H2": 42.96},  # target year
        2011: {"H1": 30.56, "H2": 35.61},
    }

    for year, periods in scenario_prices.items():
        year_id = _get_year_id(cur, year)
        for code, price in periods.items():
            period_id = _get_period_id(cur, code)
            volume_mn = round(random.uniform(0.5, 3.0), 2)
            cur.execute(
                """
                INSERT OR REPLACE INTO share_purchases
                    (year_id, period_id, price, volume_mn, source)
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    year_id,
                    period_id,
                    price,
                    volume_mn,
                    "SEC 10-K (synthetic)",
                ),
            )

    conn.commit()


def populate_decoy_prices(conn: sqlite3.Connection):
    """Insert additional rows (2014-2017) to act as red herrings."""
    cur = conn.cursor()

    decoy_years = [2014, 2015, 2016, 2017]
    for year in decoy_years:
        year_id = _get_year_id(cur, year)
        for code in ("H1", "H2"):
            period_id = _get_period_id(cur, code)
            price = round(random.uniform(25, 60), 2)
            volume_mn = round(random.uniform(0.5, 3.5), 2)
            cur.execute(
                """
                INSERT OR REPLACE INTO share_purchases
                    (year_id, period_id, price, volume_mn, source)
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    year_id,
                    period_id,
                    price,
                    volume_mn,
                    "Synthetic decoy",  # source string
                ),
            )

    conn.commit()


def populate_volatility_and_pension(conn: sqlite3.Connection):
    """Fill distraction tables with random but plausible data."""
    cur = conn.cursor()

    # Stock-volatility noise
    for year in range(2010, 2018):
        year_id = _get_year_id(cur, year)
        expected_vol = round(random.uniform(15, 35), 1)
        cur.execute(
            "INSERT OR REPLACE INTO stock_volatility(year_id, expected_vol) VALUES (?, ?);",
            (year_id, expected_vol),
        )

    # Pension-expense noise
    for year in range(2010, 2018):
        year_id = _get_year_id(cur, year)
        expense_mn = round(random.uniform(30, 60), 1)
        cur.execute(
            "INSERT OR REPLACE INTO pension_expenses(year_id, expense_mn) VALUES (?, ?);",
            (year_id, expense_mn),
        )

    conn.commit()

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_reference_data(conn)
        populate_core_prices(conn)
        populate_decoy_prices(conn)
        populate_volatility_and_pension(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
