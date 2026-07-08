import argparse
import sqlite3
from datetime import date
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This augmented generator builds on the minimal database created for the simple
scenario but introduces a richer – and deliberately more *distracting* –
financial schema.  The essential facts required to answer the task remain
present, yet they are now scattered across multiple relational tables and
surrounded by additional, irrelevant data.

Schema overview
===============
1. reporting_periods
   • id (PK)
   • period_end  – ISO-8601 date string (YYYY-MM-DD)
   • fiscal_year – integer (e.g. 2015)
   • quarter     – integer 1-4

2. loan_products
   • id (PK)
   • product_code – short mnemonic (e.g. "HELOC")
   • description  – human-readable text

3. home_equity_balances
   • period_id   – FK → reporting_periods.id
   • product_id  – FK → loan_products.id
   • notional_bil – REAL, outstanding balance in *billions* of USD
   (PRIMARY KEY on (period_id, product_id))

4. consumer_mortgage_balances  (Distractor – **not** needed for the task)
   • period_id, segment, notional_bil

5. auto_loan_balances          (Distractor)
   • period_id, brand, notional_bil

The answer – 72.4 % – can be retrieved by:
    a) selecting the *reporting_periods.id* whose period_end is '2015-12-31';
    b) summing *notional_bil* for that period across *loan_products* to obtain
       the portfolio total;
    c) reading the *HELOC* notional for the same period;
    d) calculating HELOC / total.

The additional tables, extra periods and product categories are included to
make naïve reasoning or brute-force enumeration more error-prone.
"""

# --------------------------------------------------------------------------------------
# Helper routines
# --------------------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reporting_periods (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            period_end   TEXT UNIQUE NOT NULL,  -- YYYY-MM-DD
            fiscal_year  INTEGER NOT NULL,
            quarter      INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_products (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            product_code TEXT UNIQUE NOT NULL,
            description  TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS home_equity_balances (
            period_id     INTEGER NOT NULL,
            product_id    INTEGER NOT NULL,
            notional_bil  REAL    NOT NULL,
            PRIMARY KEY (period_id, product_id),
            FOREIGN KEY (period_id)  REFERENCES reporting_periods(id),
            FOREIGN KEY (product_id) REFERENCES loan_products(id)
        );
        """
    )

    # Distractor tables --------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS consumer_mortgage_balances (
            period_id    INTEGER NOT NULL,
            segment      TEXT    NOT NULL,
            notional_bil REAL    NOT NULL,
            FOREIGN KEY (period_id) REFERENCES reporting_periods(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS auto_loan_balances (
            period_id    INTEGER NOT NULL,
            brand        TEXT    NOT NULL,
            notional_bil REAL    NOT NULL,
            FOREIGN KEY (period_id) REFERENCES reporting_periods(id)
        );
        """
    )

    conn.commit()


# --------------------------------------------------------------------------------------
# Data population helpers
# --------------------------------------------------------------------------------------

def _insert_reporting_periods(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    """Insert several period_end dates and return list of (id, period_end)."""
    periods = [
        "2013-12-31",
        "2014-12-31",
        "2015-06-30",
        "2015-12-31",  # <-- the crucial date for our task
        "2016-06-30",
        "2016-12-31",
    ]
    ids = []
    for p in periods:
        fiscal_year = int(p[:4])
        quarter = 4 if p.endswith("12-31") else 2  # rough simplification
        cur.execute(
            "INSERT OR IGNORE INTO reporting_periods (period_end, fiscal_year, quarter) VALUES (?, ?, ?);",
            (p, fiscal_year, quarter),
        )
        cur.execute("SELECT id FROM reporting_periods WHERE period_end = ?;", (p,))
        period_id = cur.fetchone()[0]
        ids.append((period_id, p))
    return ids


def _insert_loan_products(cur: sqlite3.Cursor) -> List[Tuple[int, str]]:
    products = [
        ("FIXED",  "Fixed-rate home-equity loans"),
        ("HELOC",  "Home-equity lines of credit (revolving)"),
        ("OTHER",  "Other home-equity exposures"),
    ]
    ids = []
    for code, desc in products:
        cur.execute(
            "INSERT OR IGNORE INTO loan_products (product_code, description) VALUES (?, ?);",
            (code, desc),
        )
        cur.execute("SELECT id FROM loan_products WHERE product_code = ?;", (code,))
        pid = cur.fetchone()[0]
        ids.append((pid, code))
    return ids


def _populate_home_equity_balances(cur: sqlite3.Cursor, period_ids, product_ids):
    """Fill the home_equity_balances table with synthetic – but plausible – data."""

    # Map helpers
    pid_by_code = {code: pid for pid, code in product_ids}
    period_id_by_date = {d: pid for pid, d in period_ids}

    def add(period_end: str, fixed: float, heloc: float, other: float):
        p_id = period_id_by_date[period_end]
        rows = [
            (p_id, pid_by_code["FIXED"],  fixed),
            (p_id, pid_by_code["HELOC"],  heloc),
            (p_id, pid_by_code["OTHER"],  other),
        ]
        cur.executemany(
            "INSERT INTO home_equity_balances (period_id, product_id, notional_bil) VALUES (?, ?, ?);",
            rows,
        )

    # Data – values outside 2015-12-31 are arbitrary distractors
    add("2013-12-31", fixed=8.1, heloc=18.4, other=1.2)
    add("2014-12-31", fixed=7.5, heloc=17.2, other=1.0)
    add("2015-06-30", fixed=6.7, heloc=16.3, other=0.9)
    # Key record that leads to the correct answer ------------------------------
    add("2015-12-31", fixed=6.3, heloc=16.5, other=0.0)  # total = 22.8
    # Additional, potentially misleading, periods ------------------------------
    add("2016-06-30", fixed=5.9, heloc=15.8, other=0.8)
    add("2016-12-31", fixed=5.4, heloc=15.2, other=0.6)


def _populate_distractor_tables(cur: sqlite3.Cursor, period_ids):
    # consumer_mortgage_balances
    for pid, _ in period_ids:
        for segment in ("Prime", "Sub-Prime"):
            cur.execute(
                "INSERT INTO consumer_mortgage_balances (period_id, segment, notional_bil) VALUES (?, ?, ?);",
                (pid, segment, round(50 + pid * 0.3, 2)),  # meaningless numbers
            )
    # auto_loan_balances
    for pid, _ in period_ids:
        for brand in ("BrandA", "BrandB"):
            cur.execute(
                "INSERT INTO auto_loan_balances (period_id, brand, notional_bil) VALUES (?, ?, ?);",
                (pid, brand, round(10 + pid * 0.1, 2)),
            )


# --------------------------------------------------------------------------------------
# Main entry point
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        cur = conn.cursor()

        # Populate core reference data ----------------------------------------
        period_ids = _insert_reporting_periods(cur)
        product_ids = _insert_loan_products(cur)

        # Populate fact tables -------------------------------------------------
        _populate_home_equity_balances(cur, period_ids, product_ids)
        _populate_distractor_tables(cur, period_ids)

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
