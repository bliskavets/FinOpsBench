import argparse
import os
import sqlite3

"""
Synthetic Database Generator for the finance scenario.
This script builds a minimal sqlite database that contains just enough
information to answer the question:
    "How much of the 2013 amortization expense is due to the term c-2 loan facility conversion?"
The schema is intentionally simple at this stage.  Additional complexity will
be added in the augmented version of the environment.

Schema created:
1. amortization_expense
   - year INTEGER PRIMARY KEY
   - amount_million REAL     # stored as positive number, i.e. 5 == 5 million

2. amortization_breakdown
   - id INTEGER PRIMARY KEY AUTOINCREMENT
   - year INTEGER            # FK to amortization_expense(year)
   - component TEXT          # description of the driver
   - amount_million REAL     # positive number in millions

Only the rows required to compute the desired ratio are inserted, plus a few
extraneous rows for realism.
"""

def build_db(db_path: str):
    # Remove existing DB if present so repeated runs are idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute("""
        CREATE TABLE amortization_expense (
            year INTEGER PRIMARY KEY,
            amount_million REAL
        )
    """)

    cur.execute("""
        CREATE TABLE amortization_breakdown (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            component TEXT,
            amount_million REAL,
            FOREIGN KEY(year) REFERENCES amortization_expense(year)
        )
    """)

    # Insert amortization totals (values derived from the scenario table; stored as positive numbers)
    amort_rows = [
        (2011, 5.0),
        (2012, 5.0),
        (2013, 5.0),  # relevant year
        (2014, 5.0),
    ]
    cur.executemany("INSERT INTO amortization_expense(year, amount_million) VALUES (?, ?)", amort_rows)

    # Insert breakdown for 2013 (only components mentioned in the note)
    breakdown_rows = [
        (2013, "6.625% notes redemption", 4.0),
        (2013, "term c-2 loan facility conversion", 1.0),  # the piece we need
    ]
    cur.executemany("INSERT INTO amortization_breakdown(year, component, amount_million) VALUES (?, ?, ?)", breakdown_rows)

    # Also add some unrelated breakdown rows for other years (noise)
    noise_rows = [
        (2012, "bond issuance costs", 2.0),
        (2012, "credit facility fees", 3.0),
        (2014, "equipment lease termination", 2.0),
        (2014, "debt refinancing charges", 3.0),
    ]
    cur.executemany("INSERT INTO amortization_breakdown(year, component, amount_million) VALUES (?, ?, ?)", noise_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite database will be written")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
