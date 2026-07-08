import argparse
import os
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------
Augmented DB generator that *overwrites* any pre-existing minimal schema so
column mismatches cannot occur when the script is executed after the baseline
one.

Major change vs. the previous broken version:
    • Explicitly DROP the legacy `commitments` and `fx_rates` tables if they
      exist before re-creating them with the augmented schema.  This prevents
      sqlite3.OperationalError: *no column named amount* that arose when the
      table had been created earlier with the column name `amount_millions`.
"""

###############################################################################
# Helper functions
###############################################################################

def _mk_conn(db_path: str) -> sqlite3.Connection:
    """Create a connection, ensuring parent directory exists."""
    if os.path.dirname(db_path):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return sqlite3.connect(db_path)


def _reset_schema(conn: sqlite3.Connection):
    """Drop legacy tables (if any) and create the new augmented schema."""
    cur = conn.cursor()

    # Drop the old tables to avoid column-name conflicts
    cur.execute("DROP TABLE IF EXISTS commitments;")
    cur.execute("DROP TABLE IF EXISTS fx_rates;")

    # ---------------------------------------------------------------------
    # New augmented schema definitions
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE commitments (
            year            INTEGER NOT NULL,
            commitment_type TEXT    NOT NULL,
            amount          REAL    NOT NULL,   -- Nominal amount *not* in USD
            currency        TEXT    NOT NULL,   -- ISO-4217, e.g. USD / EUR
            PRIMARY KEY (year, commitment_type)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fx_rates (
            fx_date  TEXT NOT NULL,             -- YYYY-MM-DD
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL,             -- 1 unit of <currency> → USD
            PRIMARY KEY (fx_date, currency)
        );
        """
    )
    conn.commit()


def _populate_fx(conn: sqlite3.Connection):
    """Insert a minimal yet plausible FX-rate history."""
    rates = []

    def add_yearly(year: int, usd_rate_eur: float, usd_rate_gbp: float):
        dt = f"{year}-05-31"  # Same reporting date as in scenario
        rates.extend([
            (dt, "USD", 1.00),
            (dt, "EUR", usd_rate_eur),
            (dt, "GBP", usd_rate_gbp),
        ])

    add_yearly(2014, 1.36, 1.68)
    add_yearly(2015, 1.12, 1.54)  # << Needed for conversions in 2015
    add_yearly(2016, 1.10, 1.47)
    add_yearly(2017, 1.18, 1.29)

    conn.executemany(
        "INSERT INTO fx_rates (fx_date, currency, usd_rate) VALUES (?, ?, ?);",
        rates,
    )
    conn.commit()


def _populate_commitments(conn: sqlite3.Connection):
    """Insert 2015 truth data plus distractors for other years/currencies."""
    data = [
        # ------------- 2015 (relevant) -------------
        (2015, "operating leases",  427,  "USD"),
        (2015, "capital leases",     36,  "USD"),
        (2015, "long-term debt",     46,  "USD"),
        (2015, "endorsement contracts", 991, "USD"),
        (2015, "product purchase obligations", 3688, "EUR"),  # non-USD
        (2015, "other",              309,  "GBP"),            # non-USD
    ]

    # ----------- Extra noisy years (2014, 2016, 2017) -----------
    import random
    commitment_types = [
        "operating leases",
        "capital leases",
        "long-term debt",
        "endorsement contracts",
        "product purchase obligations",
        "other",
    ]
    currencies = ["USD", "EUR", "GBP"]

    for yr in (2014, 2016, 2017):
        for ctype in commitment_types:
            amount = round(random.uniform(10, 5000), 2)
            currency = random.choice(currencies)
            data.append((yr, ctype, amount, currency))

    conn.executemany(
        "INSERT INTO commitments (year, commitment_type, amount, currency) VALUES (?, ?, ?, ?);",
        data,
    )
    conn.commit()

###############################################################################
# Main entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()

    conn = _mk_conn(args.output)
    try:
        _reset_schema(conn)
        _populate_fx(conn)
        _populate_commitments(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()