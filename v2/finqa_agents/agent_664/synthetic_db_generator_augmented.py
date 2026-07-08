import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an augmented (more normalized and noisy) SQLite database that still
contains all data required to compute the average expected volatility for the
fiscal-years 2007-2009.  The previous version crashed because the helper that
retrieved surrogate‐keys produced an invalid column name.  This version fixes
that bug by using explicit helper functions with hard-coded primary-key column
names and removes the brittle string-slicing logic.
"""

ASSUMPTION_NAMES = [
    "risk_free_rate",
    "expected_term_years",
    "expected_volatility",
    "expected_dividend_yield",
    "weighted_avg_fair_value",
]

OPTION_DATA = {
    2009: {
        "risk_free_rate": 2.5,
        "expected_term_years": 6.17,
        "expected_volatility": 41.7,
        "expected_dividend_yield": 0.4,
        "weighted_avg_fair_value": 71.03,
    },
    2008: {
        "risk_free_rate": 3.2,
        "expected_term_years": 6.25,
        "expected_volatility": 37.9,
        "expected_dividend_yield": 0.3,
        "weighted_avg_fair_value": 78.54,
    },
    2007: {
        "risk_free_rate": 4.4,
        "expected_term_years": 6.25,
        "expected_volatility": 30.9,
        "expected_dividend_yield": 0.6,
        "weighted_avg_fair_value": 41.03,
    },
    # Noise row – irrelevant to the answer.
    2010: {
        "risk_free_rate": 2.1,
        "expected_term_years": 6.20,
        "expected_volatility": 28.4,
        "expected_dividend_yield": 0.5,
        "weighted_avg_fair_value": 65.12,
    },
}

PEER_VOL_ROWS = [
    (2009, "VISA", 36.4),
    (2009, "AMEX", 32.1),
    (2008, "VISA", 40.2),
    (2008, "AMEX", 29.7),
    (2007, "VISA", 27.9),
    (2007, "AMEX", 25.3),
]

MACRO_RATE_ROWS = [
    (2009, "GDP_GROWTH", -2.5),
    (2008, "GDP_GROWTH", -0.1),
    (2007, "GDP_GROWTH", 1.9),
]


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS fact_option_pricing;
        DROP TABLE IF EXISTS dimension_year;
        DROP TABLE IF EXISTS dimension_assumption;
        DROP TABLE IF EXISTS company_peer_volatility;
        DROP TABLE IF EXISTS macro_rates;

        CREATE TABLE dimension_year (
            year_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE dimension_assumption (
            assumption_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL
        );

        CREATE TABLE fact_option_pricing (
            year_id        INTEGER NOT NULL,
            assumption_id  INTEGER NOT NULL,
            value          REAL    NOT NULL,
            PRIMARY KEY (year_id, assumption_id),
            FOREIGN KEY (year_id) REFERENCES dimension_year(year_id),
            FOREIGN KEY (assumption_id) REFERENCES dimension_assumption(assumption_id)
        );

        -- Noise / distraction tables
        CREATE TABLE company_peer_volatility (
            fiscal_year INTEGER,
            peer_name   TEXT,
            volatility_percent REAL
        );

        CREATE TABLE macro_rates (
            fiscal_year INTEGER,
            indicator   TEXT,
            indicator_value REAL
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Dimension population helpers
# ---------------------------------------------------------------------------

def populate_dimensions(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Years
    for yr in sorted(OPTION_DATA.keys()):
        cur.execute("INSERT INTO dimension_year (fiscal_year) VALUES (?);", (yr,))

    # Assumptions
    for name in ASSUMPTION_NAMES:
        cur.execute("INSERT INTO dimension_assumption (name) VALUES (?);", (name,))

    conn.commit()


# ---------------------------------------------------------------------------
# Surrogate-key lookup helpers – FIXED 🛠️
# ---------------------------------------------------------------------------

def get_year_id(cur: sqlite3.Cursor, fiscal_year: int) -> int:
    """Return the *year_id* surrogate key for the given fiscal year."""
    cur.execute("SELECT year_id FROM dimension_year WHERE fiscal_year = ?;", (fiscal_year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {fiscal_year} not found in dimension_year.")
    return row[0]


def get_assumption_id(cur: sqlite3.Cursor, name: str) -> int:
    """Return the *assumption_id* surrogate key for the given assumption name."""
    cur.execute("SELECT assumption_id FROM dimension_assumption WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Assumption '{name}' not found in dimension_assumption.")
    return row[0]


# ---------------------------------------------------------------------------
# Fact table + noise population
# ---------------------------------------------------------------------------

def populate_fact_table(conn: sqlite3.Connection):
    cur = conn.cursor()

    for fiscal_year, assumptions in OPTION_DATA.items():
        year_id = get_year_id(cur, fiscal_year)
        for name, value in assumptions.items():
            assumption_id = get_assumption_id(cur, name)
            cur.execute(
                "INSERT INTO fact_option_pricing (year_id, assumption_id, value) VALUES (?, ?, ?);",
                (year_id, assumption_id, value),
            )
    conn.commit()


def populate_noise_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO company_peer_volatility (fiscal_year, peer_name, volatility_percent) VALUES (?, ?, ?);",
        PEER_VOL_ROWS,
    )
    cur.executemany(
        "INSERT INTO macro_rates (fiscal_year, indicator, indicator_value) VALUES (?, ?, ?);",
        MACRO_RATE_ROWS,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    """Create a fresh augmented SQLite database at *db_path*."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_dimensions(conn)
        populate_fact_table(conn)
        populate_noise_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with normalized schema and noise tables."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
