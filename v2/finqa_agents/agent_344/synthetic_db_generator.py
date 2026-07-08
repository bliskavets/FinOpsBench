import argparse
import sqlite3

# Synthetic Database Generator for Restricted Stock Vesting Scenario
# This script creates an SQLite database containing only the information
# needed to answer the question: "what percentage of restricted shares is set to vest after 2021?"
# The database will have one table: restricted_stock_vesting(year_bucket TEXT PRIMARY KEY, shares INTEGER)
#
# Rows (taken from the scenario’s table):
#   2017              | 1,476,832
#   2018              | 2,352,443
#   2019              | 4,358,728
#   2020              |   539,790
#   2021              |   199,850
#   thereafter        |   110,494   <-- shares vesting AFTER 2021
#   total outstanding | 9,038,137   <-- denominator for percentage calculation

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it already exists to allow idempotent runs
    cur.execute("DROP TABLE IF EXISTS restricted_stock_vesting")

    cur.execute(
        """
        CREATE TABLE restricted_stock_vesting (
            year_bucket TEXT PRIMARY KEY,
            shares      INTEGER NOT NULL
        )
        """
    )

    data = [
        ("2017", 1476832),
        ("2018", 2352443),
        ("2019", 4358728),
        ("2020", 539790),
        ("2021", 199850),
        ("thereafter", 110494),
        ("total outstanding", 9038137),
    ]

    cur.executemany("INSERT INTO restricted_stock_vesting VALUES (?, ?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for restricted stock vesting scenario.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Output SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
