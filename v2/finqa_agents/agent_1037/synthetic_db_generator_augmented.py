import argparse
import sqlite3
import random
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an augmented SQLite database that mimics a small financial-reporting
warehouse.  The DB still carries enough information to compute the percentage
change in Ball Corporation’s *adjusted* per-diluted-share earnings between
2009 and 2010, but it also contains plenty of distracting, irrelevant data so
that tool-calling agents must reason through several hops.

This file **fixes** a bug in the earlier version where duplicate dates caused a
UNIQUE-constraint violation in the `debt_levels` table.  We now guarantee that
for each `(company_id, date)` tuple the `date` value is unique by generating a
fresh ISO date string for every row.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _insert_dummy_revenue(cur: sqlite3.Cursor, company_id: int, start_year: int = 2008, end_year: int = 2012):
    """Populate the `revenues` table with synthetic *irrelevant* data."""
    for yr in range(start_year, end_year + 1):
        revenue = round(random.uniform(2_000, 8_000), 2)  # in millions USD
        cur.execute(
            "INSERT INTO revenues (company_id, year, revenue) VALUES (?, ?, ?)",
            (company_id, yr, revenue),
        )


def _insert_dummy_debt(cur: sqlite3.Cursor, company_id: int, n_records: int = 20):
    """Populate the `debt_levels` table with noisy, irrelevant data.

    We *must* guarantee unique `(company_id, date)` combinations to satisfy the
    PRIMARY KEY constraint.  We therefore keep a set of dates already used for
    the current company and regenerate when collisions occur.
    """
    base_date = datetime(2008, 1, 1)
    used_dates = set()

    for _ in range(n_records):
        # Generate a unique random date within a 5-year window
        while True:
            delta_days = random.randint(0, 365 * 5)
            date_iso = (base_date + timedelta(days=delta_days)).strftime("%Y-%m-%d")
            if date_iso not in used_dates:
                used_dates.add(date_iso)
                break  # We found an unused date

        debt_val = round(random.uniform(100, 900), 2)  # USD millions
        cur.execute(
            "INSERT INTO debt_levels (company_id, date, debt_usd_m) VALUES (?, ?, ?)",
            (company_id, date_iso, debt_val),
        )


# ---------------------------------------------------------------------------
# Main DB builder
# ---------------------------------------------------------------------------

def build_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop tables if they already exist so that re-running is idempotent
    for tbl in ["debt_levels", "revenues", "eps_data", "eps_types", "companies"]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY,
            ticker  TEXT UNIQUE,
            name    TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE eps_types (
            id          INTEGER PRIMARY KEY,
            label       TEXT UNIQUE,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE eps_data (
            company_id   INTEGER,
            year         INTEGER,
            eps_type_id  INTEGER,
            value        REAL,
            unit         TEXT,
            PRIMARY KEY (company_id, year, eps_type_id),
            FOREIGN KEY (company_id)  REFERENCES companies(id),
            FOREIGN KEY (eps_type_id) REFERENCES eps_types(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE revenues (
            company_id INTEGER,
            year       INTEGER,
            revenue    REAL,
            PRIMARY KEY (company_id, year)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE debt_levels (
            company_id INTEGER,
            date       TEXT,
            debt_usd_m REAL,
            PRIMARY KEY (company_id, date)
        )
        """
    )

    # ---------------------------------------------------------------------
    # Seed reference tables
    # ---------------------------------------------------------------------
    companies = [
        (1, "BLL", "Ball Corporation"),
        (2, "ACME", "Acme Industries"),
        (3, "FOO", "Foo Bar Holdings"),
    ]
    cur.executemany("INSERT INTO companies (id, ticker, name) VALUES (?, ?, ?)", companies)

    eps_types = [
        (1, "adjusted", "Per-diluted-share earnings adjusted for one-off items"),
        (2, "as_reported", "Per-diluted-share GAAP earnings"),
        (3, "gaap", "Legacy GAAP EPS metric"),
    ]
    cur.executemany("INSERT INTO eps_types (id, label, description) VALUES (?, ?, ?)", eps_types)

    # Crucial EPS rows for Ball Corporation (company_id = 1)
    eps_data_ball = [
        (1, 2010, 1, 2.36, "USD/share"),  # adjusted
        (1, 2009, 1, 1.96, "USD/share"),
        (1, 2008, 1, 1.74, "USD/share"),
        # Distractor EPS rows (other types)
        (1, 2010, 2, 2.96, "USD/share"),
        (1, 2009, 2, 2.05, "USD/share"),
        (1, 2008, 2, 1.62, "USD/share"),
        (1, 2010, 3, 2.91, "USD/share"),
        (1, 2009, 3, 2.02, "USD/share"),
    ]
    cur.executemany(
        "INSERT INTO eps_data (company_id, year, eps_type_id, value, unit) VALUES (?, ?, ?, ?, ?)",
        eps_data_ball,
    )

    # EPS rows for other companies (noise)
    for comp_id in [2, 3]:
        for yr in [2008, 2009, 2010, 2011]:
            for et_id in [1, 2]:
                val = round(random.uniform(0.5, 5.0), 2)
                cur.execute(
                    "INSERT INTO eps_data (company_id, year, eps_type_id, value, unit) VALUES (?, ?, ?, ?, ?)",
                    (comp_id, yr, et_id, val, "USD/share"),
                )

    # Populate noisy revenue & debt tables
    for cid in [1, 2, 3]:
        _insert_dummy_revenue(cur, cid)
        _insert_dummy_debt(cur, cid)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic financial database (fixed version)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
