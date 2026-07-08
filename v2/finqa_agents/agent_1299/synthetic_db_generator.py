import argparse
import os
import sqlite3


def create_database(path: str):
    """Create a SQLite database containing the contractual-commitments data needed
    to answer the question.  The schema is intentionally minimal and captures
    only the figures that appear in the markdown table from the scenario.
    """
    # If the file already exists, start fresh so that running the generator twice
    # produces identical results.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # A single table is sufficient for the current question.
    cur.execute(
        """
        CREATE TABLE commitments (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            category         TEXT    UNIQUE NOT NULL,
            total_amount     REAL    NOT NULL,
            amount_2012      REAL,
            amount_2013_14   REAL,
            amount_2015_16   REAL,
            amount_later     REAL
        );
        """
    )

    # Populate with the data taken from the scenario's markdown table.
    rows = [
        (
            "noncancelable operating leases",
            185.0,   # total
            31.0,    # 2012
            63.0,    # 2013-14
            57.0,    # 2015-16
            34.0     # later
        ),
        (
            "other purchase commitments",
            160.0,
            112.0,
            38.0,
            10.0,
            None    # later – not provided in the table
        ),
        (
            "total",
            345.0,
            143.0,
            101.0,
            67.0,
            34.0
        )
    ]

    cur.executemany(
        """
        INSERT INTO commitments (
            category, total_amount, amount_2012, amount_2013_14,
            amount_2015_16, amount_later
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB with contractual commitments data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )

    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
