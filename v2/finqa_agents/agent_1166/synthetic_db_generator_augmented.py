import argparse
import sqlite3
from pathlib import Path
from datetime import date

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database generator builds on the minimal database produced in
`synthetic_db_generator.py` but introduces additional structure and a fair
amount of "distractor" data so that the reasoning path from raw data to the
final answer spans multiple hops and is less obvious.

Key design decisions for the augmented DB:

1.  Cash–flow information is no longer stored in a single row per year.  It is
    split by *activity category* (operating / investing / financing) inside the
    `cash_flow_statement` table.

2.  Working-capital information is decomposed into individual drivers
    (inventory, receivables, payables, etc.) and stored in
    `working_capital_drivers`.  The figure we ultimately need (111.6) is now
    the *sum* of three driver rows for FY-2017.

3.  Extra, irrelevant tables (`acquisitions`, `credit_facilities`) and extra
    years of data are included to make the environment noisier.

Despite the additional complexity, the correct answer is still reachable via
these steps:
   • read the operating-cash rows for 2016 & 2017 → compute the increase
   • sum the 2017 working-capital driver rows → obtain 111.6
   • compute the percentage
"""

###############################################################################
# Schema helpers
###############################################################################

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Cash-flow statement split by activity category
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_statement (
            year       INTEGER,
            activity   TEXT,            -- 'operating', 'investing', 'financing'
            amount     REAL,            -- expressed in *millions*
            PRIMARY KEY (year, activity)
        )
        """
    )

    # 2) Working-capital broken into granular drivers
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS working_capital_drivers (
            year     INTEGER,
            driver   TEXT,              -- e.g. 'inventory', 'receivables'
            amount   REAL,              -- contribution in millions (+/-)
            PRIMARY KEY (year, driver)
        )
        """
    )

    # 3) A couple of additional, entirely irrelevant tables (distractors)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            close_date        TEXT,
            target            TEXT,
            enterprise_value  REAL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS credit_facilities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_name TEXT,
            commitment    REAL,
            maturity      TEXT
        )
        """
    )

    conn.commit()


###############################################################################
# Data population helpers
###############################################################################

def populate_cash_flow_statement(cur: sqlite3.Cursor):
    # Values in *millions*; investing/financing numbers are fabricated noise.
    data = [
        # year, activity, amount
        (2015, "operating", 1500.0),
        (2015, "investing", -1200.0),
        (2015, "financing", -300.0),

        (2016, "operating", 1688.4),
        (2016, "investing", -1351.4),
        (2016, "financing", -231.0),

        (2017, "operating", 1900.5),
        (2017, "investing", -1285.8),
        (2017, "financing", -655.4),

        (2018, "operating", 2420.9),
        (2018, "investing", -1298.9),
        (2018, "financing", -755.1),

        # Noise years
        (2019, "operating", 2600.0),
        (2019, "investing", -1400.0),
        (2019, "financing", -800.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO cash_flow_statement (year, activity, amount) VALUES (?, ?, ?)",
        data,
    )


def populate_working_capital_drivers(cur: sqlite3.Cursor):
    # Driver breakdowns for selected years (values in millions)
    data = [
        # FY-2016 ‑- numbers are irrelevant to the final answer but add texture
        (2016, "inventory", 35.0),
        (2016, "receivables", 20.0),
        (2016, "payables", -10.0),

        # FY-2017 (these must sum to 111.6)
        (2017, "inventory", 40.0),
        (2017, "receivables", 30.0),
        (2017, "payables", 41.6),

        # FY-2018 – distractor data
        (2018, "inventory", -5.0),
        (2018, "receivables", 12.0),
        (2018, "payables", -20.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO working_capital_drivers (year, driver, amount) VALUES (?, ?, ?)",
        data,
    )


def populate_distractor_tables(cur: sqlite3.Cursor):
    acquisitions = [
        (str(date(2018, 11, 2)), "KapStone Paper and Packaging", 4900.0),
        (str(date(2016, 6, 15)), "TimberCo LLC", 850.0),
    ]
    cur.executemany(
        "INSERT INTO acquisitions (close_date, target, enterprise_value) VALUES (?, ?, ?)",
        acquisitions,
    )

    facilities = [
        ("Revolving Credit Facility", 3500.0, "2022-07-01"),
        ("Delayed Draw Term Loan", 3800.0, "2025-03-07"),
    ]
    cur.executemany(
        "INSERT INTO credit_facilities (facility_name, commitment, maturity) VALUES (?, ?, ?)",
        facilities,
    )

###############################################################################
# Main build routine
###############################################################################

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # ensure a clean slate each time

    conn = sqlite3.connect(db_path)
    try:
        create_tables(conn)
        cur = conn.cursor()
        populate_cash_flow_statement(cur)
        populate_working_capital_drivers(cur)
        populate_distractor_tables(cur)
        conn.commit()
    finally:
        conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
