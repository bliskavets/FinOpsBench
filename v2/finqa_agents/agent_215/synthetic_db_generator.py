import argparse
import os
import sqlite3

"""
This script builds a *minimal* synthetic SQLite database that contains the
information required to answer the question:
    "what was the change pre-tax catastrophe losses from 2016 to 2017 in thousands"

Only a single table is needed at this stage.  More complexity will be added in
synthetic_db_generator_augmented.py later in the pipeline.

Table: pre_tax_catastrophe_losses
    year            INTEGER PRIMARY KEY
    loss_millions   REAL            -- loss amount expressed in USD millions

A handful of years are inserted (2013-2017) so that the agent cannot rely on
a trivial two-row table while still having exactly the numbers that matter.
"""

def build_database(db_path: str):
    # Remove the old database if it exists so the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE pre_tax_catastrophe_losses (
            year INTEGER PRIMARY KEY,
            loss_millions REAL NOT NULL
        )
        """
    )

    # Populate with the values from the embedded table in the scenario
    data = [
        (2013, 194.0),
        (2014, 56.3),
        (2015, 53.8),
        (2016, 301.2),
        (2017, 1472.6),
    ]
    cur.executemany(
        "INSERT INTO pre_tax_catastrophe_losses (year, loss_millions) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
