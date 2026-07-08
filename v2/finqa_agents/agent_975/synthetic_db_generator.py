import argparse
import sqlite3
from pathlib import Path


"""
synthetic_db_generator.py
-------------------------
Creates a minimal SQLite database that models the share-repurchase activity
excerpted in the scenario description.  The dataset is limited to what is
required to answer the question:

    "In October 2018, what was the total cost for repurchasing the
     1,360,987 shares?"

The total cost is *not* stored explicitly.  It must be derived later from the
number of shares and the average price per share.  For fidelity (and for use
in subsequent, more complex versions of the environment) we also store the
neighbouring months from the original filing, even though they are not
strictly necessary for the minimal answer.
"""


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            period          TEXT    NOT NULL,   -- e.g. "October 2018"
            shares          INTEGER NOT NULL,   -- total number of shares purchased
            average_price   REAL    NOT NULL    -- USD, e.g. 66.34
        );
        """
    )
    conn.commit()


def populate_minimal_data(conn: sqlite3.Connection):
    """Insert the rows necessary for the question (and a few surrounding ones)."""
    rows = [
        ("October 2018", 1_360_987, 66.34),
        ("November 2018",   450_000, 61.36),
        ("December 2018",   912_360, 53.93),
    ]
    conn.executemany(
        "INSERT INTO share_repurchases (period, shares, average_price) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be stored.",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists (helpful when tests run from temp dirs)
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Build database
    # ------------------------------------------------------------------
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_minimal_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()