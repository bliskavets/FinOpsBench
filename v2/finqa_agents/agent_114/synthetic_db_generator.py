import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create the minimal synthetic finance database needed for the task.

    The question concerns the average liabilities for interest and penalties on
    unrecognised tax benefits for the years 2001-2013.  In the narrative
    snippet we actually have figures for the three most recent years only
    (2011-2013).  To mirror this, the database stores those three yearly
    observations; any agent needing the earlier years will discover that the
    data are simply not recorded.
    """

    # Start from a clean slate every time the generator is run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table schema: one row per fiscal year with the liability expressed in
    # millions of USD.
    cur.execute(
        """
        CREATE TABLE interest_penalties (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        )
        """
    )

    # Populate with the figures extracted from the scenario text.
    sample_rows = [
        (2011, 15.0),
        (2012, 10.0),
        (2013, 9.0),
    ]
    cur.executemany("INSERT INTO interest_penalties VALUES (?, ?)", sample_rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)
