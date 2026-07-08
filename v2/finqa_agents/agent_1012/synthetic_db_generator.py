import argparse
import sqlite3
from pathlib import Path

"""
This generator creates a minimal SQLite database that captures the information
necessary to answer the sample financial-report question:

    "In 2007 what was the percent of the total number of shares purchased after 11/24/07?"

Only one table – issuer_purchases – is required.  It stores each repurchase
period from the disclosure, together with the total number of shares
purchased in that period (column `(a)` of the original table).  All other
columns from the disclosure are included for completeness but are not needed
for the computation.  Rows are inserted exactly as they appear in the
scenario.

Schema
------
issuer_purchases
    id               INTEGER PRIMARY KEY AUTOINCREMENT
    period_label     TEXT    -- e.g. "9/30/07 to 10/26/07"
    period_start     TEXT    -- ISO date string YYYY-MM-DD (optional convenience)
    period_end       TEXT    -- ISO date string YYYY-MM-DD (optional convenience)
    total_shares     INTEGER -- column (a)
    avg_price        REAL    -- numeric part of column (b)
    announced_shares INTEGER -- column (c)
    remaining_value  INTEGER -- numeric part of column (d)

The script is idempotent: if the database already exists it will be removed
and recreated so that subsequent runs always produce the same contents.
"""

# Raw data – mirrors the disclosure table
RAW_ROWS = [
    {
        "period_label": "9/30/07 to 10/26/07",
        "period_start": "2007-09-30",
        "period_end": "2007-10-26",
        "total_shares": 2_972_951,
        "avg_price": 18.84,
        "announced_shares": 2_964_225,
        "remaining_value": 4_267_375_081,
    },
    {
        "period_label": "10/27/07 to 11/23/07",
        "period_start": "2007-10-27",
        "period_end": "2007-11-23",
        "total_shares": 5_709_917,
        "avg_price": 17.23,
        "announced_shares": 5_706_600,
        "remaining_value": 4_169_061_854,
    },
    {
        "period_label": "11/24/07 to 12/31/07",
        "period_start": "2007-11-24",
        "period_end": "2007-12-31",
        "total_shares": 25_064_045,
        "avg_price": 16.04,
        "announced_shares": 25_064_045,
        "remaining_value": 3_767_061_887,
    },
]

# The "total" summary row is stored separately for convenience.
TOTAL_ROW = {
    "period_label": "total",
    "period_start": None,
    "period_end": None,
    "total_shares": 33_746_913,
    "avg_price": 16.49,
    "announced_shares": 33_734_870,
    "remaining_value": None,
}


def generate_db(path: Path):
    if path.exists():
        path.unlink()  # start fresh to keep generator deterministic

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        # Create the table
        cur.execute(
            """
            CREATE TABLE issuer_purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                period_label TEXT,
                period_start TEXT,
                period_end TEXT,
                total_shares INTEGER,
                avg_price REAL,
                announced_shares INTEGER,
                remaining_value INTEGER
            );
            """
        )

        # Insert detailed rows
        for row in RAW_ROWS:
            cur.execute(
                """
                INSERT INTO issuer_purchases (
                    period_label, period_start, period_end,
                    total_shares, avg_price, announced_shares, remaining_value
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    row["period_label"],
                    row["period_start"],
                    row["period_end"],
                    row["total_shares"],
                    row["avg_price"],
                    row["announced_shares"],
                    row["remaining_value"],
                ),
            )

        # Insert the summary row as well
        cur.execute(
            """
            INSERT INTO issuer_purchases (
                period_label, period_start, period_end,
                total_shares, avg_price, announced_shares, remaining_value
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (
                TOTAL_ROW["period_label"],
                TOTAL_ROW["period_start"],
                TOTAL_ROW["period_end"],
                TOTAL_ROW["total_shares"],
                TOTAL_ROW["avg_price"],
                TOTAL_ROW["announced_shares"],
                TOTAL_ROW["remaining_value"],
            ),
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create.")
    args = parser.parse_args()

    output_path = Path(args.output)
    generate_db(output_path)
    print(f"Synthetic database created at {output_path.resolve()}")


if __name__ == "__main__":
    main()