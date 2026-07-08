import argparse
import sqlite3
import os

"""
This script generates a **minimal** synthetic sqlite database that contains
all the information required to answer the question:

    "How much of the 2015 capital plan is for PTC expenditures?"

The schema is intentionally simple at this stage (it will be enriched in the
augmented version).  Two tables are created:

1. capital_plan
   Columns:
       year INTEGER PRIMARY KEY
       total_billions REAL   -- Total capital plan for that year in billions of dollars

2. ptc_expenditures
   Columns:
       year INTEGER PRIMARY KEY
       ptc_millions REAL      -- Portion of the capital plan earmarked for PTC in millions of dollars

Only the rows that are strictly necessary to compute the required percentage
are inserted (2014 and 2015).  Extra years will be added later in the augmented
version.
"""

def build_database(path: str):
    # Remove database if it already exists to start from a clean slate
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE capital_plan (
            year            INTEGER PRIMARY KEY,
            total_billions  REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE ptc_expenditures (
            year          INTEGER PRIMARY KEY,
            ptc_millions  REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate tables with minimal required data
    # ------------------------------------------------------------------
    capital_plan_rows = [
        (2014, 4.1),
        (2015, 4.3),  # <— the row that really matters for our question
    ]
    ptc_rows = [
        (2014, 350.0),  # fabricated but plausible number, not needed for the answer
        (2015, 450.0),  # <— key datum
    ]

    cur.executemany("INSERT INTO capital_plan VALUES (?, ?);", capital_plan_rows)
    cur.executemany("INSERT INTO ptc_expenditures VALUES (?, ?);", ptc_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database successfully created at: {args.output}")


if __name__ == "__main__":
    main()
