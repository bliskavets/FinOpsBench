import argparse
import sqlite3
from pathlib import Path

"""
This script creates a minimal SQLite database that contains all of the
information required to answer the question:
"What was the percent of the Entergy Corporation cash-flow shortfall from the
 target determined in 2011?"

For the basic (non-augmented) environment we store exactly the data items that
matter and nothing more.  Two tables are created:

1. cash_flow_targets
   Columns: year INTEGER PRIMARY KEY, target_billion REAL
   Stores the operating cash-flow target (in billions of dollars) for each year.

2. cash_flow_shortfalls
   Columns: year INTEGER PRIMARY KEY, shortfall_million REAL
   Stores the shortfall with respect to the target (in millions of dollars) for
   the same metric.

The percentage shortfall can be derived by converting the shortfall to billions
and dividing by the target.
"""

def create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()
    # Drop if exist to allow re-generation
    cur.execute("DROP TABLE IF EXISTS cash_flow_targets;")
    cur.execute("DROP TABLE IF EXISTS cash_flow_shortfalls;")

    cur.execute(
        """
        CREATE TABLE cash_flow_targets (
            year            INTEGER PRIMARY KEY,
            target_billion  REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cash_flow_shortfalls (
            year               INTEGER PRIMARY KEY,
            shortfall_million  REAL NOT NULL
        );
        """
    )

    con.commit()


def populate_data(con: sqlite3.Connection) -> None:
    """Insert the synthetic data rows required for the task."""
    cur = con.cursor()

    # Insert the single year we care about – 2011 – with the values
    # mentioned in the scenario description.
    target_2011 = 3.35          # $3.35 billion target
    shortfall_2011 = 221        # $221 million shortfall

    cur.execute(
        "INSERT INTO cash_flow_targets (year, target_billion) VALUES (?, ?);",
        (2011, target_2011),
    )
    cur.execute(
        "INSERT INTO cash_flow_shortfalls (year, shortfall_million) VALUES (?, ?);",
        (2011, shortfall_2011),
    )

    # Optionally add a couple of distractor rows (not required yet, keep basic)
    con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
