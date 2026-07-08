import argparse
import sqlite3
from random import uniform, choice, seed

"""synthetic_db_generator_augmented.py
------------------------------------------------
A *richer* synthetic SQLite database that mirrors a more realistic corporate
finance data-model.  The schema is deliberately decomposed into multiple tables
so that any answering system will have to perform additional joins / hops to
retrieve the relevant figures.

Schema
======
companies
    id          INTEGER   PRIMARY KEY
    symbol      TEXT      UNIQUE NOT NULL   -- e.g. "VNO"
    name        TEXT      NOT NULL

fiscal_periods
    id          INTEGER   PRIMARY KEY
    company_id  INTEGER   NOT NULL REFERENCES companies(id)
    fiscal_year INTEGER   NOT NULL          -- e.g. 2011
    quarter     TEXT      NOT NULL          -- "1st", "2nd", ...
    UNIQUE(company_id, fiscal_year, quarter)

quarter_prices
    id          INTEGER   PRIMARY KEY
    period_id   INTEGER   NOT NULL REFERENCES fiscal_periods(id)
    high_price  REAL      NOT NULL
    low_price   REAL      NOT NULL

quarter_dividends
    id          INTEGER   PRIMARY KEY
    period_id   INTEGER   NOT NULL REFERENCES fiscal_periods(id)
    dividend    REAL      NOT NULL

The *answer-critical* data (Vornado / VNO for FY-2011) are inserted exactly as
per the original scenario.  Additional, seemingly plausible clutter is added
for other companies and years so that an uninformed agent may follow false
leads.
"""

# ---------------------------------------------------------------------------
# Helpers for populating noisy / distractor data
# ---------------------------------------------------------------------------

def _insert_random_prices(cur, period_id: int):
    """Insert a random price row for *period_id* (non-critical filler)."""
    high = round(uniform(40.0, 120.0), 2)
    # Ensure low is always below high and reasonably separated
    low = round(high - uniform(5.0, 30.0), 2)
    cur.execute(
        "INSERT INTO quarter_prices (period_id, high_price, low_price) VALUES (?, ?, ?);",
        (period_id, high, low),
    )


def _insert_random_dividend(cur, period_id: int):
    """Insert a random dividend (could be zero) for *period_id*."""
    div = round(uniform(0.0, 1.25), 2)
    cur.execute(
        "INSERT INTO quarter_dividends (period_id, dividend) VALUES (?, ?);",
        (period_id, div),
    )


# ---------------------------------------------------------------------------
# Core DB-generation routines
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")  # enforce referential integrity

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id      INTEGER PRIMARY KEY,
            symbol  TEXT UNIQUE NOT NULL,
            name    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS fiscal_periods (
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL REFERENCES companies(id),
            fiscal_year INTEGER NOT NULL,
            quarter     TEXT    NOT NULL,
            UNIQUE(company_id, fiscal_year, quarter)
        );

        CREATE TABLE IF NOT EXISTS quarter_prices (
            id          INTEGER PRIMARY KEY,
            period_id   INTEGER NOT NULL REFERENCES fiscal_periods(id),
            high_price  REAL NOT NULL,
            low_price   REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS quarter_dividends (
            id        INTEGER PRIMARY KEY,
            period_id INTEGER NOT NULL REFERENCES fiscal_periods(id),
            dividend  REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_primary_data(conn: sqlite3.Connection):
    """Insert the *true* data for Vornado (symbol VNO) required to answer the Q."""
    cur = conn.cursor()

    # 1. Company row
    cur.execute(
        "INSERT OR IGNORE INTO companies (symbol, name) VALUES (?, ?);",
        ("VNO", "Vornado Realty Trust"),
    )
    vno_id = cur.execute("SELECT id FROM companies WHERE symbol = 'VNO';").fetchone()[0]

    # 2. Critical fiscal periods for FY-2011 (quarters 1–4)
    data_2011 = {
        "1st": (93.53, 82.12, 0.69),
        "2nd": (98.42, 86.85, 0.69),
        "3rd": (98.77, 72.85, 0.69),
        "4th": (84.30, 68.39, 0.69),
    }

    for quarter, (high, low, div) in data_2011.items():
        cur.execute(
            "INSERT OR IGNORE INTO fiscal_periods (company_id, fiscal_year, quarter) VALUES (?, ?, ?);",
            (vno_id, 2011, quarter),
        )
        period_id = cur.execute(
            "SELECT id FROM fiscal_periods WHERE company_id = ? AND fiscal_year = 2011 AND quarter = ?;",
            (vno_id, quarter),
        ).fetchone()[0]

        # Prices
        cur.execute(
            "INSERT OR IGNORE INTO quarter_prices (period_id, high_price, low_price) VALUES (?, ?, ?);",
            (period_id, high, low),
        )
        # Dividends
        cur.execute(
            "INSERT OR IGNORE INTO quarter_dividends (period_id, dividend) VALUES (?, ?);",
            (period_id, div),
        )

    conn.commit()


def populate_noise(conn: sqlite3.Connection):
    """Add additional companies / periods with randomised numbers to distract agents."""
    seed(42)  # stable pseudo-randomness for reproducibility
    cur = conn.cursor()

    # A handful of fictitious tickers
    tickers = [
        ("ABC", "Alpha Beta Corp"),
        ("XYZ", "Xylon Yards Ltd"),
        ("FOO", "FooBar Industries"),
        ("BAR", "BarBaz Holdings"),
    ]

    # Insert companies
    for symbol, name in tickers:
        cur.execute("INSERT OR IGNORE INTO companies (symbol, name) VALUES (?, ?);", (symbol, name))

    company_ids = {
        row[1]: row[0] for row in cur.execute("SELECT id, symbol FROM companies;").fetchall()
    }

    # Generate random fiscal data for years 2010-2013 (inclusive)
    years = [2010, 2011, 2012, 2013]
    quarters = ["1st", "2nd", "3rd", "4th"]

    for symbol in tickers:
        comp_id = company_ids[symbol[0]]
        for yr in years:
            for q in quarters:
                # Skip if already exist (e.g., VNO 2011 we inserted above)
                cur.execute(
                    "INSERT OR IGNORE INTO fiscal_periods (company_id, fiscal_year, quarter) VALUES (?, ?, ?);",
                    (comp_id, yr, q),
                )
                period_id = cur.execute(
                    "SELECT id FROM fiscal_periods WHERE company_id = ? AND fiscal_year = ? AND quarter = ?;",
                    (comp_id, yr, q),
                ).fetchone()[0]
                _insert_random_prices(cur, period_id)
                _insert_random_dividend(cur, period_id)

    # Also add *other* years for VNO to be extra noisy
    vno_id = company_ids["VNO"]
    for yr in [2010, 2012, 2013]:
        for q in quarters:
            cur.execute(
                "INSERT OR IGNORE INTO fiscal_periods (company_id, fiscal_year, quarter) VALUES (?, ?, ?);",
                (vno_id, yr, q),
            )
            period_id = cur.execute(
                "SELECT id FROM fiscal_periods WHERE company_id = ? AND fiscal_year = ? AND quarter = ?;",
                (vno_id, yr, q),
            ).fetchone()[0]
            _insert_random_prices(cur, period_id)
            _insert_random_dividend(cur, period_id)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with extra distraction & multi-table schema.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_primary_data(conn)
        populate_noise(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
