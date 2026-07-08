import argparse
import sqlite3
import os

"""
This script generates a **minimal** sqlite database that contains all the
information required to compute the expected growth rate in amortization
expense for fiscal-year 2010.

Schema
======
1. historical_amortization
   - year                 INTEGER  (e.g. 2009)
   - expense_millions     REAL     (amortization expense in USD millions)

2. forecast_amortization
   - year                 INTEGER  (e.g. 2010)
   - expense_thousands    INTEGER  (amortization expense *as provided* by the
                                   company forecast, in USD thousands)

Only the rows that are necessary to answer the target question are inserted.
(Additional rows will be added in the *augmented* generator later.)
"""

def generate_database(path: str):
    # Delete the file if it already exists so that repeated runs are idempotent
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.execute("""
        CREATE TABLE historical_amortization (
            year INTEGER PRIMARY KEY,
            expense_millions REAL NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE forecast_amortization (
            year INTEGER PRIMARY KEY,
            expense_thousands INTEGER NOT NULL
        )
    """)

    # Populate tables with the values provided in the scenario
    historical_rows = [
        (2007, 9.2),
        (2008, 9.3),
        (2009, 7.4),  # value needed for the computation
    ]
    forecast_rows = [
        (2010, 5425),  # USD thousands – value needed for the computation
        (2011, 1430),
    ]

    cur.executemany(
        "INSERT INTO historical_amortization(year, expense_millions) VALUES (?, ?)",
        historical_rows,
    )

    cur.executemany(
        "INSERT INTO forecast_amortization(year, expense_thousands) VALUES (?, ?)",
        forecast_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output sqlite database path")
    args = parser.parse_args()

    generate_database(args.output)

    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()