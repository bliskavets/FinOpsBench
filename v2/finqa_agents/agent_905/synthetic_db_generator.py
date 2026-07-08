import argparse
import sqlite3

"""
synthetic_db_generator.py

Creates a small SQLite database representing the non-cancelable operating
lease schedule that appears in the scenario description.  Only the data
required to answer the target question are inserted.

Tables created
--------------
1. operating_leases
   Columns:
       year TEXT PRIMARY KEY   -- e.g. "2016", "2017", "thereafter"
       payment INTEGER         -- payment amount in thousands of dollars

2. lease_summary
   Columns:
       name TEXT PRIMARY KEY   -- descriptor, currently only "total_min_future_payments"
       amount INTEGER          -- total minimum future lease payments in thousands

The numbers match the scenario:
    2016        6,306
    2017        6,678
    2018        6,260
    2019        5,809
    2020        5,580
    thereafter  21,450
    TOTAL       52,083
"""

def build_database(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they exist so that the script is idempotent
    cur.execute("DROP TABLE IF EXISTS operating_leases")
    cur.execute("DROP TABLE IF EXISTS lease_summary")

    # 1. Year-by-year operating lease payments
    cur.execute(
        """
        CREATE TABLE operating_leases (
            year TEXT PRIMARY KEY,
            payment INTEGER
        )
        """
    )

    # 2. Summary table (currently only holds the grand total)
    cur.execute(
        """
        CREATE TABLE lease_summary (
            name TEXT PRIMARY KEY,
            amount INTEGER
        )
        """
    )

    # Insert the data from the scenario (amounts are in thousands)
    lease_data = [
        ("2016", 6306),
        ("2017", 6678),
        ("2018", 6260),
        ("2019", 5809),
        ("2020", 5580),
        ("thereafter", 21450),
    ]
    cur.executemany("INSERT INTO operating_leases(year, payment) VALUES (?, ?)", lease_data)

    # Insert the total minimum future lease payments
    cur.execute(
        "INSERT INTO lease_summary(name, amount) VALUES (?, ?)",
        ("total_min_future_payments", 52083),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
