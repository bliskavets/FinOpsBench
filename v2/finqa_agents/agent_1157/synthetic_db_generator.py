import argparse
import os
import sqlite3
from datetime import date


def create_tables(cur):
    """Create minimal schema to capture collateral figures needed for the task."""

    # Cash collateral figures are expressed in *millions* of USD
    cur.execute(
        """
        CREATE TABLE cash_collateral (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,
            direction TEXT CHECK(direction IN ('received','paid')) NOT NULL,
            amount_millions REAL NOT NULL
        )
        """
    )

    # Liquid-securities collateral figures are expressed in *billions* of USD
    cur.execute(
        """
        CREATE TABLE liquid_securities_collateral (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,
            direction TEXT CHECK(direction IN ('received','posted')) NOT NULL,
            amount_billion REAL NOT NULL
        )
        """
    )


def populate_seed_data(cur):
    """Insert the specific 31-Dec-2009 data points extracted from the scenario."""

    # Cash collateral (table row "nettingadjustment … cash collateral received/paid")
    cash_rows = [
        ("2009-12-31", "received", 65468),  # 65 468 million USD
        ("2009-12-31", "paid",      39218),  # 39 218 million USD (unused for the answer)
    ]
    cur.executemany(
        "INSERT INTO cash_collateral (report_date, direction, amount_millions) VALUES (?,?,?)",
        cash_rows,
    )

    # Liquid-securities collateral sentence: "$ 15.5 billion and $ 11.7 billion, respectively"
    sec_rows = [
        ("2009-12-31", "received", 15.5),  # 15.5 billion USD
        ("2009-12-31", "posted",   11.7),  # not needed for the answer
    ]
    cur.executemany(
        "INSERT INTO liquid_securities_collateral (report_date, direction, amount_billion) VALUES (?,?,?)",
        sec_rows,
    )


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB with collateral data")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Recreate the database from scratch if it already exists
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_tables(cur)
    populate_seed_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
