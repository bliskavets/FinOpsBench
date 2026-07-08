import argparse
import os
import sqlite3

"""
Synthetic database generator for the finance scenario.
It creates the minimal schema needed to answer the question:
    "Dodd-Frank was responsible for what total negative impact, in millions, on revenue in 2011 and 2012?"

The required pieces of information are:
    2011  ->  75  (million USD)
    2012  -> 314  (million USD)

The database therefore contains a single table `regulatory_impacts` with:
    regulation_name   TEXT
    year              INTEGER
    impact_millions   INTEGER  (negative values stored as positive magnitudes; the sign is implicit by context)

Two rows are inserted for the Dodd-Frank regulation and the respective years.
"""

def build_db(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Fresh build – start clean
    cur.execute("DROP TABLE IF EXISTS regulatory_impacts;")

    cur.execute(
        """
        CREATE TABLE regulatory_impacts (
            regulation_name   TEXT NOT NULL,
            year              INTEGER NOT NULL,
            impact_millions   INTEGER NOT NULL,
            PRIMARY KEY (regulation_name, year)
        );
        """
    )

    # Insert the two necessary rows
    data = [
        ("Dodd-Frank", 2011, 75),
        ("Dodd-Frank", 2012, 314),
    ]
    cur.executemany(
        "INSERT INTO regulatory_impacts (regulation_name, year, impact_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the sqlite DB to generate.")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()