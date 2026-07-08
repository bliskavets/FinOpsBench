import argparse
import os
import sqlite3
from datetime import datetime


def create_database(db_path: str):
    """Create an SQLite database and populate it with the minimal data required
    to answer the question about the ratio of RSRS to RPSRS unrecognized
    compensation expense as of 2011-12-31.
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Connect (this will create the file if it does not yet exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table schema
    # ------------------------------------------------------------------
    #  We keep the schema intentionally small for the initial (non-augmented)
    #  environment – only the fields strictly necessary to compute the ratio.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS compensation_expense (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date        TEXT    NOT NULL,          -- ISO date string (e.g. 2011-12-31)
            award_type        TEXT    NOT NULL,          -- RSRS, RPSRS_CONVERTED, etc.
            description       TEXT    NOT NULL,
            amount_million    REAL    NOT NULL           -- amount expressed in millions USD
        );
        """
    )

    # ------------------------------------------------------------------
    # Data relevant to the question
    # ------------------------------------------------------------------
    rows = [
        (
            "2011-12-31",
            "RSRS",
            "Unrecognized compensation expense associated with the 2011 RSRS",
            19.0,
        ),
        (
            "2011-12-31",
            "RPSRS_CONVERTED",
            "Unrecognized compensation expense associated with the RPSRS converted as part of the spin-off",
            10.0,
        ),
    ]

    cur.executemany(
        """
        INSERT INTO compensation_expense (as_of_date, award_type, description, amount_million)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the RSRS/RPSRS ratio task.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Where to place the generated SQLite DB file."
    )
    args = parser.parse_args()

    create_database(args.output)
