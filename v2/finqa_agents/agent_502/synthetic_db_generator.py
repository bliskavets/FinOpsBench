import argparse
import sqlite3
import os

"""
This script generates a **minimal** SQLite database that stores the amounts of
future contingent acquisition obligations ‑ specifically the *deferred
acquisition payments* split by year.  Only the data strictly necessary to
compute the change from 2019 to 2020 is inserted, but the schema allows other
rows/years to be added later.

Schema
======
Table: deferred_acquisition_payments
    year   INTEGER PRIMARY KEY
    amount REAL    -- stored in millions, as provided in the scenario

For the base (non-augmented) environment we insert the figures directly taken
from the scenario table:
    2019 → 65.7
    2020 → 20.0
    2021 → 23.6  (included for completeness)
    2022 →  4.7  (included for completeness)
    2023 → 10.2  (included for completeness)
    9999 →  2.7  (acts as the “thereafter” bucket)

Running the script
==================
python synthetic_db_generator.py --output synthetic_finance.db
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create")
    args = parser.parse_args()

    # Remove existing db so repeated runs start cleanly
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE deferred_acquisition_payments (
            year   INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        )
        """
    )

    # Figures taken from the scenario (amounts in millions)
    data = [
        (2019, 65.7),
        (2020, 20.0),
        (2021, 23.6),
        (2022, 4.7),
        (2023, 10.2),
        (9999, 2.7)  # use 9999 to represent the "thereafter" bucket
    ]

    cur.executemany("INSERT INTO deferred_acquisition_payments (year, amount) VALUES (?, ?)", data)
    conn.commit()
    conn.close()

    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()