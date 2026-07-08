import argparse
import sqlite3
import os

"""
This script builds a minimal SQLite database that contains exactly the data
required to answer the sample question:

"for 2011 , tax related assets were how much of total current assets and prepaids?"

Schema
------
1. prepaid_other_current_assets
   - id          INTEGER PRIMARY KEY AUTOINCREMENT
   - year        INTEGER  (e.g. 2011, 2012)
   - caption     TEXT     (line item description)
   - amount_kusd INTEGER  (amount in thousands of USD)

The table is populated with the 2011 figures that appear in the scenario
description as well as the corresponding 2012 figures.  Storing an additional
period makes it possible to create multi-row query patterns later on while
keeping the database compact for the baseline environment.

Only the rows needed for the computation are included.  If you extend the
environment later (the augmented version), feel free to split this table or
add additional distracting rows.  For the current step, simplicity is key.
"""

def build_database(db_path: str):
    # Ensure any pre-existing file is removed to start with a clean slate.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE prepaid_other_current_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            caption TEXT NOT NULL,
            amount_kusd INTEGER NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert rows for 2011 (amounts are in thousands of USD)
    # ------------------------------------------------------------------
    rows_2011 = [
        (2011, "prepaid income tax", 31384),
        (2011, "prepaid operating ground leases", 49585),
        (2011, "value added tax and other consumption tax receivables", 81276),
        (2011, "prepaid assets", 28031),
        (2011, "other miscellaneous current assets", 59997),
        (2011, "balance", 250273),  # total of the above line items
    ]

    # ------------------------------------------------------------------
    # Insert rows for 2012 (not strictly necessary for the answer but
    # they help make the DB look slightly more realistic and allow for
    # future multi-period queries).
    # ------------------------------------------------------------------
    rows_2012 = [
        (2012, "prepaid income tax", 57665),
        (2012, "prepaid operating ground leases", 56916),
        (2012, "value added tax and other consumption tax receivables", 22443),
        (2012, "prepaid assets", 19037),
        (2012, "other miscellaneous current assets", 66790),
        (2012, "balance", 222851),
    ]

    cur.executemany(
        "INSERT INTO prepaid_other_current_assets (year, caption, amount_kusd) VALUES (?,?,?);",
        rows_2011 + rows_2012,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
