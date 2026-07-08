import argparse
import sqlite3

"""
This script builds a very small SQLite database that contains just enough
information to answer the question:
    "what percentage of contractual obligations for future payments under
    existing debt and lease commitments and purchase obligations at
    december 31 , 2014 due in 2015 are purchase obligations?"

For the non-augmented environment we include only one table – `obligations` –
with three columns:
    category TEXT   – the kind of contractual obligation
    year     INT    – calendar year when the payment is due
    amount   REAL   – dollar amount in millions

Only the rows needed for the 2015 calculation are inserted.  Later, in the
augmented version, we will extend the schema and the data volume.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create the table from scratch to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS obligations;")
    cur.execute(
        """
        CREATE TABLE obligations (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year     INTEGER NOT NULL,
            amount   REAL NOT NULL
        );
        """
    )

    # Insert the 2015 contractual obligation figures (amounts are in millions)
    data_2015 = [
        ("maturities_of_long_term_debt", 2015, 742),
        ("debt_obligations_with_right_of_offset", 2015, 2014),
        ("lease_obligations", 2015, 142),
        ("purchase_obligations", 2015, 3266),
        ("total", 2015, 4150),
    ]

    cur.executemany(
        "INSERT INTO obligations (category, year, amount) VALUES (?, ?, ?);",
        data_2015,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
