import argparse
import sqlite3
import os

# ---------------------------------------------------------------------------
# Synthetic database generator
#
# This script builds a very small SQLite database that contains exactly the
# information required to answer the question:
#     "what is the total cash used for the repurchase of shares during the
#      last three months of the year, (in millions)?"
#
# The information is placed in a single table called `share_repurchase` with
# one row per month (October, November, December) plus one convenience "total"
# row that mirrors the layout in the original filing.  While the total row is
# not strictly necessary to compute the answer (it can be recomputed from the
# three monthly rows), including it allows for alternative reasoning paths.
# ---------------------------------------------------------------------------

MONTHLY_DATA = [
    # month,            shares_purchased, average_price_paid
    ("october 1 - 31",     2_140_511,        20.54),
    ("november 1 - 30",    1_126_378,        22.95),
    ("december 1 - 31",    1_881_992,        22.97),
]

# Pre-computed total row (taken from the source table)
TOTAL_ROW = ("total", 5_148_881, 21.96)


def build_database(db_path: str):
    # Remove existing DB if present for idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE share_repurchase (
            month TEXT PRIMARY KEY,
            shares_purchased INTEGER NOT NULL,
            average_price REAL NOT NULL
        )
        """
    )

    # Insert monthly data
    cur.executemany(
        "INSERT INTO share_repurchase (month, shares_purchased, average_price) VALUES (?, ?, ?)",
        MONTHLY_DATA + [TOTAL_ROW],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
