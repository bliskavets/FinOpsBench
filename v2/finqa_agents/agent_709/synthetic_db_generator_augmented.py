import argparse
import os
import sqlite3
from datetime import date, timedelta
import random

"""
Augmented synthetic database generator for the Sysco restricted-cash scenario.

The previous version failed because the helper that retrieves the primary-key
column name (_get_id) built the name heuristically (table[:-1] + '_id').  That
worked for plural-suffixed table names such as "employees" → "employee_id", but
breaks for our tables ("dim_date" → "dim_dat_id").  We now provide an explicit
mapping so the correct column is selected for each table.
"""

###############################################################################
# Helper functions                                                             #
###############################################################################

def _reset_db(path: str):
    """Remove existing DB (if any) so that generation is idempotent."""
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    """Create an augmented relational schema."""

    # --- Core entities -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE dim_date (
            date_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            iso_date    TEXT UNIQUE NOT NULL            -- e.g. "2006-07-01"
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cash_category (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,            -- e.g. "insurance_trusts"
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE restricted_cash_detail (
            row_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            date_id     INTEGER NOT NULL REFERENCES dim_date(date_id),
            category_id INTEGER NOT NULL REFERENCES cash_category(category_id),
            amount      INTEGER NOT NULL                 -- stored in dollars
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE restricted_cash_total (
            date_id     INTEGER PRIMARY KEY,
            total_amt   INTEGER NOT NULL,
            FOREIGN KEY (date_id) REFERENCES dim_date(date_id)
        );
        """
    )

    # --- Irrelevant / decoy tables ------------------------------------------
    cur.execute(
        """
        CREATE TABLE hedge_swaps (
            swap_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            start_date  TEXT,
            notional    INTEGER,
            fair_value  REAL,
            status      TEXT
        );
        """
    )

###############################################################################
# Data insertion helpers                                                      #
###############################################################################

def _insert_dates(cur: sqlite3.Cursor, date_list):
    cur.executemany("INSERT INTO dim_date (iso_date) VALUES (?)", [(d,) for d in date_list])


def _insert_categories(cur: sqlite3.Cursor, categories):
    """categories: list of (code, description)"""
    cur.executemany(
        "INSERT INTO cash_category (code, description) VALUES (?, ?)",
        categories,
    )


def _get_id(cur: sqlite3.Cursor, table: str, col: str, value):
    """Return the primary-key id for *value* in *table* where *col* = value."""
    # Explicit mapping from table → primary-key column
    id_col_map = {
        "dim_date": "date_id",
        "cash_category": "category_id",
    }
    if table not in id_col_map:
        raise ValueError(f"Unknown table '{table}' for _get_id helper")
    id_col = id_col_map[table]

    cur.execute(f"SELECT {id_col} FROM {table} WHERE {col} = ?", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No id in {table} where {col} = {value}")
    return row[0]


def _insert_cash_row(cur, date_iso, category_code, amount):
    date_id = _get_id(cur, "dim_date", "iso_date", date_iso)
    cat_id = _get_id(cur, "cash_category", "code", category_code)
    cur.execute(
        "INSERT INTO restricted_cash_detail (date_id, category_id, amount) VALUES (?,?,?)",
        (date_id, cat_id, amount),
    )

###############################################################################
# Main generator logic                                                        #
###############################################################################

def populate_data(cur: sqlite3.Cursor):
    """Populate the schema with the core and some noise data."""

    # Key dates (one relevant, two distractors)
    dates = [
        "2005-07-02",  # distractor (previous year)
        "2006-07-01",  # *** relevant ***
        "2007-06-30",  # distractor (next year)
    ]
    _insert_dates(cur, dates)

    # Cash categories – some are irrelevant
    categories = [
        ("insurance_trusts", "Funds deposited in insurance trusts"),
        ("escrow_acquisitions", "Escrow funds related to acquisitions"),
        ("legal_reserve", "Restricted cash reserved for litigation"),
        ("environmental_deposit", "Environmental compliance deposits"),
    ]
    _insert_categories(cur, categories)

    # Insert detailed amounts (only first two categories contribute to total)
    core_data = {
        # date_iso: {category_code: amount, ...}
        "2005-07-02": {
            "insurance_trusts": 80_410_000,
            "escrow_acquisitions": 21_321_000,
        },
        "2006-07-01": {
            "insurance_trusts": 82_653_000,  # relevant numerator
            "escrow_acquisitions": 19_621_000,
        },
    }

    # Populate the rows for core categories
    for date_iso, cat_dict in core_data.items():
        for cat_code, amt in cat_dict.items():
            _insert_cash_row(cur, date_iso, cat_code, amt)

    # Add some irrelevant data (non-zero for distractor date only)
    noise_amounts = {
        "2005-07-02": {
            "legal_reserve": 5_000_000,
        },
        "2007-06-30": {
            "insurance_trusts": 83_000_000,
            "escrow_acquisitions": 20_000_000,
            "environmental_deposit": 2_500_000,
        },
    }
    for date_iso, cat_dict in noise_amounts.items():
        for cat, amt in cat_dict.items():
            _insert_cash_row(cur, date_iso, cat, amt)

    # Insert totals for each date in our dim_date table
    cur.execute("SELECT date_id FROM dim_date")
    for (date_id,) in cur.fetchall():
        cur.execute(
            "SELECT SUM(amount) FROM restricted_cash_detail WHERE date_id = ?",
            (date_id,),
        )
        total_amt = cur.fetchone()[0] or 0
        cur.execute(
            "INSERT INTO restricted_cash_total (date_id, total_amt) VALUES (?,?)",
            (date_id, total_amt),
        )

    # Insert some decoy entries in hedge_swaps
    dummy_dates = [str(date(2005, 3, 1) + timedelta(days=i * 30)) for i in range(10)]
    for d in dummy_dates:
        cur.execute(
            "INSERT INTO hedge_swaps (start_date, notional, fair_value, status) VALUES (?,?,?,?)",
            (
                d,
                random.choice([100_000_000, 350_000_000, 500_000_000]),
                random.uniform(-40_000_000, 10_000_000),
                random.choice(["OPEN", "CLOSED", "TERMINATED"]),
            ),
        )

###############################################################################
# Entry-point                                                                 #
###############################################################################

def create_db(path: str):
    _reset_db(path)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to output sqlite file"
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
