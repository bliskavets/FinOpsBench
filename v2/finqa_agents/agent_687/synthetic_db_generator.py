import argparse
import sqlite3

"""
synthetic_db_generator.py
------------------------
This script creates a very small SQLite database that contains exactly the data
needed to answer the sample question about the percentage difference in natural
gas marketed volumes between 2010 and 2011.

Schema
======
Table: operating_information
    year INTEGER PRIMARY KEY
    natural_gas_marketed_bcf INTEGER NOT NULL
    natural_gas_gross_margin REAL
    physically_settled_volumes_bcf INTEGER

Only three rows are inserted (2010-2012) so that later tools can retrieve the
numbers for 2010 and 2011 and compute the requested percentage difference.
"""

def generate_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create the table to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS operating_information")
    cur.execute(
        """
        CREATE TABLE operating_information (
            year INTEGER PRIMARY KEY,
            natural_gas_marketed_bcf INTEGER NOT NULL,
            natural_gas_gross_margin REAL,
            physically_settled_volumes_bcf INTEGER
        )
        """
    )

    # Insert the synthetic data (values taken from the scenario table)
    rows = [
        (2010, 919, 0.18, 1874),
        (2011, 845, 0.06, 1724),
        (2012, 709, -0.07, 1433),
    ]
    cur.executemany(
        "INSERT INTO operating_information VALUES (?, ?, ?, ?)", rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance database with operating information."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()