import argparse
import sqlite3
from datetime import datetime

"""
Synthetic Database Generator (Step 2)
------------------------------------
This script builds a minimal SQLite database that is sufficient to answer
our target question:

    "What is the estimated price of Hologic common stock used in the
     transaction for the Biolucent acquisition?"

Schema design (minimal, will be expanded in the augmented version):

1. Table: acquisitions
   Columns:
     • id                INTEGER PRIMARY KEY
     • acquirer          TEXT              – Name of the acquiring company
     • target            TEXT              – Name of the target company
     • acquisition_date  TEXT (ISO‐8601)   – Date of closing
     • shares_issued     INTEGER           – Number of shares issued as part
                                             of consideration
     • share_value_total REAL              – Total dollar value of the shares
                                             issued (same unit as the notes –
                                             thousands of USD)

For the Biolucent deal we insert:
  shares_issued     = 2314
  share_value_total = 63200     (i.e. $63,200 – numbers in thousands)

A second dummy acquisition row is added to avoid trivial single-row selection
and to act as noise for later agent reasoning.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            acquirer TEXT NOT NULL,
            target TEXT NOT NULL,
            acquisition_date TEXT NOT NULL,
            shares_issued INTEGER NOT NULL,
            share_value_total REAL NOT NULL
        )
        """
    )

    # Insert the primary row for the Biolucent acquisition
    cur.execute(
        """
        INSERT INTO acquisitions (acquirer, target, acquisition_date,
                                  shares_issued, share_value_total)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            "Hologic, Inc.",
            "Biolucent, Inc.",
            "2007-09-18",
            2314,
            63200.0,
        ),
    )

    # Add a decoy acquisition for slight complexity
    cur.execute(
        """
        INSERT INTO acquisitions (acquirer, target, acquisition_date,
                                  shares_issued, share_value_total)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            "Hologic, Inc.",
            "Genova Imaging, LLC",
            "2008-03-12",
            5000,
            150000.0,
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the Biolucent acquisition question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
