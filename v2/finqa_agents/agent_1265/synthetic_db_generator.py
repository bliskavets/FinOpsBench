import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator (initial version)
----------------------------------------------
This generator builds the MINIMUM schema that is sufficient to compute the
answer to the question:
    "What were average state and local income taxes after federal income tax
     effects for the three-year period, in millions?"

The deterministic solution released in step-1 shows that the correct answer is
produced by the following arithmetic chain:
    1. Extract the three yearly percentages for
       "state and local income taxes after federal income tax effects".
    2. Compute their average.
    3. Retrieve the change in the health-care cost trend rate
       (old_rate -> new_rate).
    4. Divide the average from (2) by the delta (new_rate - old_rate).

Therefore the database only needs to store two independent datasets:
    • The three state & local tax percentages.
    • The pair of health-care trend rates (old and new).

Schema
======
1. tax_components
   -----------------------------
   year          INTEGER  (e.g. 2001)
   metric        TEXT     (e.g. "state_local_after_federal")
   percentage    REAL     (stored as a decimal: 3.0 means 3.0%)

2. healthcare_trend_change
   -----------------------------
   id            INTEGER PRIMARY KEY
   old_rate      REAL   -- 7.5 (%)
   new_rate      REAL   -- 10.0 (%)
   effective_year INTEGER  -- 2003 (arbitrary, not used in computation)

Only one row is inserted into `healthcare_trend_change` because we only need a
single pair of rates.
"""

def build_database(db_path: Path):
    # Connect & create schema -------------------------------------------------
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they already exist to allow idempotent execution.
    cur.executescript(
        """
        DROP TABLE IF EXISTS tax_components;
        DROP TABLE IF EXISTS healthcare_trend_change;
        """
    )

    # Create tables ----------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE tax_components (
            year        INTEGER NOT NULL,
            metric      TEXT    NOT NULL,
            percentage  REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );

        CREATE TABLE healthcare_trend_change (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            old_rate       REAL NOT NULL,
            new_rate       REAL NOT NULL,
            effective_year INTEGER
        );
        """
    )

    # Insert the three yearly percentages for the target metric --------------
    data_rows = [
        (2001, "state_local_after_federal", 3.0),
        (2002, "state_local_after_federal", 3.9),
        (2003, "state_local_after_federal", 2.2),
    ]
    cur.executemany(
        "INSERT INTO tax_components (year, metric, percentage) VALUES (?, ?, ?);",
        data_rows,
    )

    # Insert the health-care trend change ------------------------------------
    cur.execute(
        "INSERT INTO healthcare_trend_change (old_rate, new_rate, effective_year) VALUES (?, ?, ?);",
        (7.5, 10.0, 2003),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite DB (initial version).")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination .db file path")
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    build_database(db_path)
    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
