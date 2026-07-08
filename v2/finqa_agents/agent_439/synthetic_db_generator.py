import argparse
import sqlite3

"""
synthetic_db_generator.py
-------------------------
This script creates a minimal SQLite database that stores the information
required to answer the question:
    "In 2016 what was the ratio of the AAA/AAA to AA-/AA3 exposure to the
     A+/A1 to A-/A3 exposure (both net of all collateral)?"

Schema (very small for the initial environment):
    derivative_receivables (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rating_category TEXT,                 -- e.g. "AAA/AAA to AA-/AA3"
        year INTEGER,                         -- e.g. 2016
        exposure_net_all_collateral REAL      -- stored in millions USD
    )

Only the rows absolutely necessary for answering the question are added.  More
rows and tables will be added later in the *augmented* version.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS derivative_receivables")

    cur.execute(
        """
        CREATE TABLE derivative_receivables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rating_category TEXT NOT NULL,
            year INTEGER NOT NULL,
            exposure_net_all_collateral REAL NOT NULL
        )
        """
    )

    # Insert the minimal set of rows necessary to compute the requested ratio.
    rows = [
        ("AAA/AAA to AA-/AA3", 2016, 11449.0),   # value is in millions USD
        ("A+/A1 to A-/A3",      2016,  8505.0),

        # We also add the 2015 row equivalents so that the table looks a bit
        # more realistic, even though they are not required for the initial
        # solution. They might be useful for alternative reasoning paths.
        ("AAA/AAA to AA-/AA3", 2015, 10371.0),
        ("A+/A1 to A-/A3",      2015, 10595.0)
    ]

    cur.executemany(
        "INSERT INTO derivative_receivables (rating_category, year, exposure_net_all_collateral) VALUES (?,?,?)",
        rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored. Defaults to synthetic_finance.db"
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
