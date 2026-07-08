import argparse
import sqlite3
import os

"""Synthetic DB Generator (initial version)
This script creates a minimal SQLite database that contains the data
necessary to answer the question:
    "What is the difference between Firth Rixson's goodwill and the RTI's?"

Schema (initial version)
------------------------
acquisitions
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    company_name    TEXT UNIQUE NOT NULL
    goodwill_amount INTEGER NOT NULL   -- amount recognised (in $ millions)

Only a handful of insertions are required for the current task, but a few
extra rows are inserted to avoid trivial solutions and to be reused in the
future augmentation step.
"""

def build_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Create acquisitions table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS acquisitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT UNIQUE NOT NULL,
                goodwill_amount INTEGER NOT NULL
            )
            """
        )

        # Populate table (amounts are expressed in the same units as the scenario – $ millions)
        acquisitions_data = [
            ("Firth Rixson", 1801),
            ("RTI", 298),
            ("Tital", 117),
            # Additional rows – unrelated to the direct question but realistic in context.
            ("Arconic Fastening Systems and Rings", 2200),
            ("Arconic Power and Propulsion", 1647),
        ]

        cur.executemany(
            "INSERT OR IGNORE INTO acquisitions (company_name, goodwill_amount) VALUES (?, ?)",
            acquisitions_data,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for goodwill question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination path for the SQLite database")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
