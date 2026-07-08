import argparse
import sqlite3

"""
This script creates a tiny synthetic SQLite database that contains exactly the
information needed to answer the sample question:

    "What percentage of the 2017 derivative receivable ratings were ratings
     equivalent to junk bonds?"

For the purposes of the question, “junk bonds” are defined as ratings below
investment-grade (i.e., BB+ / Ba1 or lower).  The database therefore only needs
one table – `derivative_ratings` – that stores, for each ratings bucket, the
percentage of derivative receivables it represents for both 2018 and 2017.

The table schema:
    derivative_ratings(
        rating_category TEXT PRIMARY KEY,
        pct_2018        INTEGER,   -- whole-number percent of exposure, 2018
        pct_2017        INTEGER    -- whole-number percent of exposure, 2017
    )

Only five rows (one per ratings bucket) are inserted.  Totals are omitted since
those can always be derived.
"""

DATA = [
    ("aaa/aaa to aa-/aa3",          31, 29),
    ("a+/a1 to a-/a3",              19, 17),
    ("bbb+/baa1 to bbb-/baa3",      32, 34),
    ("bb+/ba1 to b-/b3",            16, 18),  # junk
    ("ccc+/caa1 and below",          2,  2),   # junk
]


def build_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Re-create table from scratch every time for idempotency
    cur.execute("DROP TABLE IF EXISTS derivative_ratings")

    cur.execute(
        """
        CREATE TABLE derivative_ratings (
            rating_category TEXT PRIMARY KEY,
            pct_2018        INTEGER NOT NULL,
            pct_2017        INTEGER NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO derivative_ratings (rating_category, pct_2018, pct_2017) VALUES (?, ?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()