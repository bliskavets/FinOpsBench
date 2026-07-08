import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator for the financial-statement scenario.

This script builds a minimal SQLite database that is *just* sufficient to
answer the question:
    "For the year ended December 2013, in billions, what was the balance of
     cash and cash equivalents?"

Schema (very small for the initial environment):
-----------------------------------------------------------------------
TABLE cash_and_cash_equivalents
    year                INTEGER   -- fiscal year-end (e.g., 2014)
    ending_balance_bln  REAL      -- year-end cash & cash equivalents, in $bn
-----------------------------------------------------------------------

We populate three rows (2012-2014) so that tools can demonstrate filtering
and selection logic even in the non-augmented environment.
"""

def build_database(db_path: Path) -> None:
    # Connect (will create file if it does not yet exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Fresh start – drop the table if it already exists so that reruns yield
    # the same deterministic state.
    cur.execute("DROP TABLE IF EXISTS cash_and_cash_equivalents;")

    cur.execute(
        """
        CREATE TABLE cash_and_cash_equivalents (
            year               INTEGER PRIMARY KEY,
            ending_balance_bln REAL NOT NULL
        );
        """
    )

    # Insert the numbers extracted from the scenario text (all figures in $bn)
    data = [
        (2012, 72.67),
        (2013, 54.07),  # <- the target answer
        (2014, 57.60),
    ]
    cur.executemany(
        "INSERT INTO cash_and_cash_equivalents (year, ending_balance_bln) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()