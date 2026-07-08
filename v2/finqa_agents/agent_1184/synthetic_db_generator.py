import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a very small SQLite database that contains just enough data to
    reproduce the information present in the scenario description that is
    required to answer the question.
    """

    # Remove a previously-existing DB (helps when the script is re-run locally)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema design (minimal for step-2):
    # ------------------------------------------------------------------
    # A single table that stores, for each year-end (December 31),
    #   • the number of restricted stock awards that remain unvested
    #   • the weighted-average grant-date fair value for those unvested awards
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE restricted_stock_awards (
            year_end              INTEGER PRIMARY KEY,          -- e.g. 2009
            unvested_awards       INTEGER NOT NULL,             -- count of awards
            weighted_avg_fair_val REAL    NOT NULL              -- $ per award
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate the table with the figures mentioned in the scenario.
    # The 2007 numbers are not essential for the final answer but are inserted
    # for a touch of realism.
    # ------------------------------------------------------------------
    data = [
        (2007, 1750000, 39.87),   # synthetic count for 2007 just for flavour
        (2008, 2049255, 47.72),
        (2009, 1441499, 44.89),
    ]

    cur.executemany(
        "INSERT INTO restricted_stock_awards VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created",
    )
    args = parser.parse_args()

    create_database(args.output)
