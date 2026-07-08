import argparse
import os
import sqlite3

"""Synthetic database generator (step-2).

This script creates the minimal SQLite database that contains the factual
numbers needed to calculate the net change in gross unrecognised tax benefits
between fiscal-year 2011 and 2012 for Skyworks Solutions, Inc.

The schema purposefully stays very small at this stage – just enough for an
agent (via higher-level tools that will be added later) to retrieve the two
figures it needs.  In the augmented step we will introduce a richer, more
fragmented schema.
"""

def create_db(path: str):
    # Remove a pre-existing file to ensure idempotency when rerun.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ────────────────────────────────────────────────────────────────────
    # Schema definition
    # ────────────────────────────────────────────────────────────────────
    # One table that keeps year-end gross unrecognised tax-benefit totals
    # expressed in *millions* of USD.
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            fiscal_year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        )
        """
    )

    # ────────────────────────────────────────────────────────────────────
    # Seed data (the real figures summarised from the disclosure)
    # ────────────────────────────────────────────────────────────────────
    data = [
        (2011, 32.1),
        (2012, 52.4),
    ]
    cur.executemany(
        "INSERT INTO unrecognized_tax_benefits (fiscal_year, amount_million) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database for the Skyworks scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
