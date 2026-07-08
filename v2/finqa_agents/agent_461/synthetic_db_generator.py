import argparse
import sqlite3

# Synthetic database generator for the pension-funding scenario.
# It creates the minimal set of tables/rows needed to answer the question:
#     "Considering the years 2012-2013, what is the increase observed in the
#      cash contributions to funded plans and benefit payments for unfunded plans?"
#
# Schema:
#   plan_contributions(year INTEGER PRIMARY KEY, amount REAL)
#       year   – calendar year of the cash contribution figure
#       amount – contributions & benefit payments in USD millions (as provided)
#
# Two rows are inserted for years 2012 and 2013 with the values 76.4 and 300.8.


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_contributions (
            year INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        (2012, 76.4),   # 2012 cash contributions & benefit payments (USD millions)
        (2013, 300.8)   # 2013 figure
    ]
    cur = conn.cursor()
    cur.executemany("INSERT OR REPLACE INTO plan_contributions (year, amount) VALUES (?, ?);", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for pension funding question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()