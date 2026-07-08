import argparse
import os
import sqlite3
from pathlib import Path

"""Synthetic database generator (step 2)
---------------------------------------
This script builds a *minimal* SQLite database that contains exactly the
information required to answer the question:

    "What was the total intrinsic value of incentive/performance unit and
     restricted share/ restricted share unit awards vested during 2016 , 2015
     and 2014 in billions?"

The database purposely models the disclosure sentence found in the 10-K:  
    "The total intrinsic value of incentive/performance unit and restricted
     share/ restricted share unit awards vested during 2016 , 2015 and 2014 was
     approximately $ .1 billion , $ .2 billion and $ .1 billion, respectively."

A single table `award_intrinsic_values` is sufficient for the *non-augmented*
version of the environment.  The table schema is:

    CREATE TABLE award_intrinsic_values(
        year                 INTEGER,
        award_type           TEXT,   -- e.g. 'incentive_and_restricted_units'
        intrinsic_value_bln  REAL    -- value expressed in *billions* of USD
    );

We store one row per (year, award_type).

Running this script will create `synthetic_finance.db` (or the path provided by
`--output`) with three rows representing 2016, 2015 and 2014.
"""

def build_database(db_path: Path) -> None:
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove an existing file so that re-runs start from a clean slate
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create table
    cur.execute(
        """
        CREATE TABLE award_intrinsic_values(
            year                 INTEGER,
            award_type           TEXT,
            intrinsic_value_bln  REAL
        );
        """
    )

    # 2. Populate with the three figures needed for the answer
    data = [
        (2016, 'incentive_and_restricted_units', 0.1),
        (2015, 'incentive_and_restricted_units', 0.2),
        (2014, 'incentive_and_restricted_units', 0.1),
    ]
    cur.executemany("INSERT INTO award_intrinsic_values VALUES(?,?,?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database needed for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
