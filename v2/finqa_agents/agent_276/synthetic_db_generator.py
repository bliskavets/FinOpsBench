import argparse
import sqlite3

"""
This script generates a minimal SQLite database that contains the data
necessary to answer the question:
    "What were total operating expenses in 2018?"

The relationship we will exploit later is:
    aircraft_fuel_expense = percent_of_total_operating_expenses * total_operating_expenses
so that:
    total_operating_expenses = aircraft_fuel_expense / (percent / 100)

For now we store the raw values for each year in a single table called
`fuel_stats`.
"""

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS fuel_stats (
    year INTEGER PRIMARY KEY,
    gallons INTEGER,
    avg_price_per_gallon REAL,
    fuel_expense_millions REAL,
    percent_operating_expenses REAL -- stored as a percentage, e.g. 23.6 for 23.6%
);
"""

DATA = [
    # (year, gallons, avg_price_per_gallon, fuel_expense_millions, percent_operating_expenses)
    (2016, 4347, 1.42, 6180, 17.6),
    (2017, 4352, 1.73, 7510, 19.6),
    (2018, 4447, 2.23, 9896, 23.6),
]


def generate_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA_SQL)
    conn.commit()

    # Clear table if it already existed, then insert fresh rows
    cur.execute("DELETE FROM fuel_stats;")
    cur.executemany(
        "INSERT INTO fuel_stats (year, gallons, avg_price_per_gallon, fuel_expense_millions, percent_operating_expenses)\n        VALUES (?, ?, ?, ?, ?);",
        DATA,
    )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
