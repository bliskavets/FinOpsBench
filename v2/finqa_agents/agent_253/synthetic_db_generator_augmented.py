import argparse
import sqlite3
from datetime import date

"""
Augmented synthetic database generator for the “Projected Benefit Payments” scenario
===================================================================================
Compared with the *minimal* version, we deliberately introduce indirections and
irrelevant data so that an agent has to traverse several tables (regions →
periods → projections) and also avoid potential traps (duplicate records in a
foreign currency, extra regions, etc.).

Schema
------
1. regions               (id, name)
2. periods               (id, start_year, end_year)
3. benefit_projections   (id, region_id → regions.id,
                            period_id → periods.id,
                            amount,
                            currency)
4. exchange_rates        (id, year, from_currency, to_currency, rate)
   └─ purely distractive; not required by the correct plan.

Only tables (1)–(3) are essential for computing the sought answer, but the
presence of table (4) and some EUR-denominated projections force an additional
branching factor.
"""

DB_PATH_DEFAULT = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper data – real values that matter
# -----------------------------------------------------------------------------
CORE_DATA = [
    # region, start_year, end_year, amount(USD-millions)
    ("US",            2020, 2020, 166.8),
    ("US",            2021, 2021, 160.0),
    ("US",            2022, 2022, 166.0),
    ("US",            2023, 2023, 170.1),
    ("US",            2024, 2024, 174.1),
    ("US",            2025, 2029, 919.9),

    ("International", 2020, 2020,  47.9),
    ("International", 2021, 2021,  49.1),
    ("International", 2022, 2022,  50.1),
    ("International", 2023, 2023,  54.3),
    ("International", 2024, 2024,  58.0),
    ("International", 2025, 2029, 308.3),  # <- THIS ROW YIELDS THE ANSWER
]

# -----------------------------------------------------------------------------
# Additional distractive data
# -----------------------------------------------------------------------------
DISTRACTION_REGIONS = [
    ("EMEA",),
    ("APAC",),
]

DISTRACTION_PROJECTIONS = [
    # Same International 2025-2029 period but expressed in EUR → will mislead
    ("International", 2025, 2029, 280.0, "EUR"),
    ("EMEA",          2025, 2029, 310.0, "USD"),
    ("APAC",          2022, 2022,  33.3, "JPY"),
]

EXCHANGE_RATES = [
    # against USD (simplified, one rate per year)
    (2025, "EUR", "USD", 1.12),
    (2026, "EUR", "USD", 1.11),
    (2027, "EUR", "USD", 1.10),
    (2028, "EUR", "USD", 1.09),
    (2029, "EUR", "USD", 1.09),
]


# -----------------------------------------------------------------------------
# Schema definition helpers
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS regions (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            start_year  INTEGER NOT NULL,
            end_year    INTEGER NOT NULL,
            UNIQUE(start_year, end_year)
        );

        CREATE TABLE IF NOT EXISTS benefit_projections (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id  INTEGER NOT NULL REFERENCES regions(id),
            period_id  INTEGER NOT NULL REFERENCES periods(id),
            amount     REAL    NOT NULL,  -- stored in stated currency, millions
            currency   TEXT    NOT NULL
        );

        -- purely distractive
        CREATE TABLE IF NOT EXISTS exchange_rates (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            from_currency TEXT    NOT NULL,
            to_currency   TEXT    NOT NULL,
            rate          REAL    NOT NULL
        );
        """
    )
    conn.commit()


def ensure_region(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM regions WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur = conn.execute("INSERT INTO regions(name) VALUES (?)", (name,))
    return cur.lastrowid


def ensure_period(conn: sqlite3.Connection, start: int, end: int) -> int:
    cur = conn.execute(
        "SELECT id FROM periods WHERE start_year = ? AND end_year = ?",
        (start, end),
    )
    row = cur.fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO periods(start_year, end_year) VALUES (?, ?)", (start, end)
    )
    return cur.lastrowid


def insert_projection(conn, region: str, start: int, end: int, amount: float, currency: str):
    region_id = ensure_region(conn, region)
    period_id = ensure_period(conn, start, end)
    conn.execute(
        """
        INSERT INTO benefit_projections(region_id, period_id, amount, currency)
        VALUES (?, ?, ?, ?)
        """,
        (region_id, period_id, amount, currency),
    )


def populate_core_data(conn):
    for region, s, e, amt in CORE_DATA:
        insert_projection(conn, region, s, e, amt, "USD")


def populate_distractive_data(conn):
    # extra regions
    for (rname,) in DISTRACTION_REGIONS:
        ensure_region(conn, rname)

    # projections in odd currencies / regions
    for region, s, e, amt, ccy in DISTRACTION_PROJECTIONS:
        insert_projection(conn, region, s, e, amt, ccy)

    # exchange rates
    conn.executemany(
        """
        INSERT INTO exchange_rates(year, from_currency, to_currency, rate)
        VALUES (?,?,?,?)
        """,
        EXCHANGE_RATES,
    )

    conn.commit()


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def main(db_path: str):
    conn = sqlite3.connect(db_path)
    create_schema(conn)

    # wipe previous data (idempotency)
    conn.execute("DELETE FROM benefit_projections;")
    conn.execute("DELETE FROM exchange_rates;")
    conn.execute("DELETE FROM periods;")
    conn.execute("DELETE FROM regions;")
    conn.commit()

    populate_core_data(conn)
    populate_distractive_data(conn)

    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=DB_PATH_DEFAULT)
    args = parser.parse_args()
    main(args.output)
