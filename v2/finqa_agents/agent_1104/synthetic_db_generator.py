import argparse
import sqlite3
import os

"""Synthetic database generator for the depreciation scenario.

This script builds a very small SQLite database that contains the annual
(depreciation-related) expense figures for several business segments.  The
database is *just* rich enough to allow an agent, via properly designed tools,
to recover the number needed to answer the question about the electronics and
performance materials segment.

Schema (v1):
    Table: depreciation_expense
        segment_name       TEXT PRIMARY KEY
        annual_expense_mm  INTEGER    -- absolute annual depreciation expense

All monetary amounts are stored as integers representing millions of dollars.
"""

def build_database(path: str) -> None:
    # Remove an existing db so that running the generator twice yields the same file
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE depreciation_expense (
            segment_name TEXT PRIMARY KEY,
            annual_expense_mm INTEGER NOT NULL
        )
        """
    )

    # Populate with the numbers extracted from the disclosure
    data = [
        ("Merchant Gases", 24),      # value inside parentheses for that segment
        ("Electronics and Performance Materials", 11)  # value we care about
    ]

    cur.executemany(
        "INSERT INTO depreciation_expense (segment_name, annual_expense_mm) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance DB created at: {args.output}")


if __name__ == "__main__":
    main()