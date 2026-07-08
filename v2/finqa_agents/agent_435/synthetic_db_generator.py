import argparse
import sqlite3
from datetime import datetime

# -----------------------------------------------------------------------------
# Synthetic DB Generator (Step 2)
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains exactly the data
# required to answer the question:
#     "what is the total amount of cash used for stock repurchase during
#      november 2005 , in millions?"
#
# The synthetic data are based on the markdown-table excerpt inside the scenario
# description.  We convert that information into a relational format so that
# higher-level tool abstractions (added in the next step) can query it.
# -----------------------------------------------------------------------------

def _mk_date(date_str: str) -> str:
    """Convert a mm/dd/yy string to ISO yyyy-mm-dd (naïve helper)."""
    # Accept either 1- or 2-digit days.
    month, day, year = date_str.split('/')
    year = '20' + year  # the scenario is 21-st century
    return f"{year}-{int(month):02d}-{int(day):02d}"


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_repurchases (
            id                          INTEGER PRIMARY KEY AUTOINCREMENT,
            period_start                TEXT NOT NULL, -- ISO date YYYY-MM-DD
            period_end                  TEXT NOT NULL, -- ISO date YYYY-MM-DD
            shares_purchased            INTEGER NOT NULL,
            average_price_per_share     REAL NOT NULL,
            shares_in_program           INTEGER NOT NULL,
            dollar_value_remaining_mm   REAL NOT NULL
        );
        """
    )
    conn.commit()


def load_initial_data(conn: sqlite3.Connection):
    """Insert the two rows that appear in the scenario table."""
    rows = [
        # period, shares_purchased, avg_price, shares_in_program, $ remaining (mm)
        (
            _mk_date('11/17/05'),
            _mk_date('11/30/05'),
            874_306,
            26.25,
            874_306,
            727.0,
        ),
        (
            _mk_date('12/1/05'),
            _mk_date('12/31/05'),
            1_962_213,
            27.29,
            1_962_213,
            673.4,
        ),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO stock_repurchases (
            period_start, period_end, shares_purchased,
            average_price_per_share, shares_in_program, dollar_value_remaining_mm
        ) VALUES (?,?,?,?,?,?);
        """,
        rows,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    load_initial_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()
    main(args.output)
