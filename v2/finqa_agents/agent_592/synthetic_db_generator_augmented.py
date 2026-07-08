import argparse
import sqlite3
from pathlib import Path
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator builds a considerably more
elaborate schema than the minimal variant.  The goal is to introduce extra
real-world complexity (multiple facilities, alias names, currency conversion,
etc.) so that an autonomous agent has to reason through additional hops while
still leaving a deterministic path to the correct answer.

Schema
======
1. facilities
   id               INTEGER  PK
   name             TEXT     -- canonical facility name
   primary_currency TEXT     -- reporting / contractual currency (e.g. "USD")
   start_date       TEXT     -- ISO date string YYYY-MM-DD

2. facility_aliases
   id           INTEGER  PK
   facility_id  INTEGER  FK ➜ facilities.id
   alias        TEXT     -- alternative naming convention often used in filings

3. facility_limits
   id             INTEGER  PK
   facility_id    INTEGER  FK ➜ facilities.id
   limit_type     TEXT     -- e.g. "LOC", "TOTAL", "CP" (commercial paper)
   amount         REAL     -- numeric value of the limit *in the column currency*
   currency       TEXT     -- ISO currency code of *this* amount
   effective_date TEXT     -- ISO date the limit became effective

4. loc_outstanding
   id             INTEGER  PK
   facility_id    INTEGER  FK ➜ facilities.id
   report_date    TEXT     -- ISO date YYYY-MM-DD
   amount         REAL     -- outstanding amount
   currency       TEXT     -- ISO currency code corresponding to amount

5. currency_rates
   id        INTEGER  PK
   fx_date   TEXT     -- ISO date for which the rate is applicable
   currency  TEXT     -- ISO currency code (e.g. EUR, GBP)
   usd_rate  REAL     -- how many USD per 1 unit of *currency*

The correct answer is still driven exclusively by data for the
"US committed bank credit facility" (facility_id = 1).
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def make_connection(db_path: str):
    """Create parent directories (if needed) and return a sqlite3 connection."""
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            primary_currency TEXT NOT NULL,
            start_date TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facility_aliases (
            id INTEGER PRIMARY KEY,
            facility_id INTEGER NOT NULL,
            alias TEXT NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES facilities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facility_limits (
            id INTEGER PRIMARY KEY,
            facility_id INTEGER NOT NULL,
            limit_type TEXT NOT NULL,  -- e.g. "LOC"
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            effective_date TEXT NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES facilities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loc_outstanding (
            id INTEGER PRIMARY KEY,
            facility_id INTEGER NOT NULL,
            report_date TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES facilities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_rates (
            id INTEGER PRIMARY KEY,
            fx_date TEXT NOT NULL,
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL,
            UNIQUE (fx_date, currency)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data seeding helpers
# ---------------------------------------------------------------------------

START_OF_2005 = "2005-01-01"
REPORT_DATE_2006 = "2006-12-31"
REPORT_DATE_2007 = "2007-12-31"


def seed_facilities(conn: sqlite3.Connection):
    cur = conn.cursor()

    facilities = [
        # id, name, currency, start_date
        (1, "US committed bank credit facility", "USD", START_OF_2005),
        (2, "European multi-currency revolver", "EUR", START_OF_2005),
        (3, "Asia standby facility", "USD", START_OF_2005),
        (4, "Bridge loan", "USD", START_OF_2005),  # has no LOC capability
    ]
    cur.executemany(
        "INSERT INTO facilities (id, name, primary_currency, start_date) VALUES (?, ?, ?, ?)",
        facilities,
    )

    # Aliases (some filings use alternative wording)
    aliases = [
        (1, 1, "US 5-year committed credit facility"),
        (2, 2, "EUR Revolver"),
        (3, 2, "European Revolving Facility"),
    ]
    cur.executemany(
        "INSERT INTO facility_aliases (id, facility_id, alias) VALUES (?, ?, ?)",
        aliases,
    )
    conn.commit()


def seed_limits(conn: sqlite3.Connection):
    cur = conn.cursor()

    limits = [
        # id, facility_id, limit_type, amount, currency, effective_date
        # US facility
        (1, 1, "LOC", 150, "USD", START_OF_2005),
        (2, 1, "TOTAL", 600, "USD", START_OF_2005),
        # European facility
        (3, 2, "LOC", 200, "EUR", START_OF_2005),
        (4, 2, "TOTAL", 650, "EUR", START_OF_2005),
        # Asia standby
        (5, 3, "LOC", 80, "USD", START_OF_2005),
        (6, 3, "TOTAL", 300, "USD", START_OF_2005),
        # Bridge loan – intentionally no LOC limit (distractor)
        (7, 4, "TOTAL", 500, "USD", START_OF_2005),
    ]
    cur.executemany(
        """
        INSERT INTO facility_limits (id, facility_id, limit_type, amount, currency, effective_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        limits,
    )
    conn.commit()


def seed_outstandings(conn: sqlite3.Connection):
    cur = conn.cursor()

    outstandings = [
        # US facility
        (1, 1, REPORT_DATE_2006, 20, "USD"),
        (2, 1, REPORT_DATE_2007, 20, "USD"),
        # European facility
        (3, 2, REPORT_DATE_2007, 150, "EUR"),
        # Asia facility
        (4, 3, REPORT_DATE_2007, 10, "USD"),
    ]
    cur.executemany(
        """
        INSERT INTO loc_outstanding (id, facility_id, report_date, amount, currency)
        VALUES (?, ?, ?, ?, ?)
        """,
        outstandings,
    )
    conn.commit()


def seed_fx_rates(conn: sqlite3.Connection):
    cur = conn.cursor()

    # A small FX table just for demonstration; real life would have many more rows.
    fx_rows = [
        # id, fx_date, currency, usd_rate  (USD per 1 unit of *currency*)
        (1, REPORT_DATE_2007, "USD", 1.0),
        (2, REPORT_DATE_2007, "EUR", 1.46),  # approx year-end 2007 EURUSD
        (3, REPORT_DATE_2007, "GBP", 2.0),
        # 2006 values
        (4, REPORT_DATE_2006, "USD", 1.0),
        (5, REPORT_DATE_2006, "EUR", 1.32),
        (6, REPORT_DATE_2006, "GBP", 1.96),
    ]
    cur.executemany(
        "INSERT INTO currency_rates (id, fx_date, currency, usd_rate) VALUES (?, ?, ?, ?)",
        fx_rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def build_database(output_path: str):
    # Start fresh by deleting any existing file
    db_file = Path(output_path)
    if db_file.exists():
        db_file.unlink()

    with make_connection(output_path) as conn:
        create_tables(conn)
        seed_facilities(conn)
        seed_limits(conn)
        seed_outstandings(conn)
        seed_fx_rates(conn)


# ---------------------------------------------------------------------------
# Entry point CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for LOC reasoning task")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")
