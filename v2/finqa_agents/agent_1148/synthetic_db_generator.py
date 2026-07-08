import argparse
import sqlite3

"""
This script creates a minimal synthetic finance SQLite database that can be
used to answer the question:
    "Based on the summary of total future payment commitments of long-term
    debt including interest, what percent of the total is due in 2019?"

Only the information strictly required for answering this question is
inserted.  Still, we keep the table generic so that it could accommodate the
other rows from the original disclosure as noise (helpful for later
augmentation).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_commitments (
            category TEXT PRIMARY KEY,
            y2019     REAL,
            y2020_21  REAL,
            y2022_23  REAL,
            thereafter REAL,
            total      REAL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data taken from the markdown table in the scenario description.
    # NOTE: values are stored in millions, exactly as presented (no $ sign).
    rows = [
        (
            "long-term debt including interest",
            508.0,
            1287.0,
            3257.0,
            8167.0,
            13219.0,
        ),
        (
            "operating leases",
            167.0,
            244.0,
            159.0,
            119.0,
            689.0,
        ),
        (
            "data acquisition",
            289.0,
            467.0,
            135.0,
            4.0,
            895.0,
        ),
        (
            "purchase obligations",
            17.0,
            22.0,
            15.0,
            8.0,
            62.0,
        ),
        (
            "commitments to unconsolidated affiliates",
            2014.0,
            2014.0,
            2014.0,
            2014.0,
            2014.0,
        ),
        (
            "benefit obligations",
            25.0,
            27.0,
            29.0,
            81.0,
            162.0,
        ),
        (
            "uncertain income tax positions",
            17.0,
            2014.0,
            2014.0,
            2014.0,
            17.0,
        ),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO payment_commitments
        (category, y2019, y2020_21, y2022_23, thereafter, total)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()