import argparse
import sqlite3
import os


def create_database(db_path: str):
    # Remove existing DB to guarantee idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table capturing the footnote for minimum lease commitments
    cur.execute(
        """
        CREATE TABLE lease_commitments (
            period TEXT PRIMARY KEY,
            rent_obligations REAL NOT NULL,
            sublease_rental_income REAL NOT NULL,   -- absolute value to be offset
            net_rent REAL NOT NULL
        )
        """
    )

    # Populate with the numbers from the disclosure (absolute values)
    rows = [
        ("2008", 323.9, 40.9, 283.0),
        ("2009", 300.9, 37.5, 263.4),
        ("2010", 267.7, 31.0, 236.7),
        ("2011", 233.7, 25.7, 208.0),
        ("2012", 197.9, 20.2, 177.7),
        ("2013 and thereafter", 871.0, 33.1, 837.9),
        ("total", 2195.1, 188.4, 2006.7),
    ]

    cur.executemany(
        "INSERT INTO lease_commitments (period, rent_obligations, sublease_rental_income, net_rent) VALUES (?,?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database to create",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
