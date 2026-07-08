import argparse
import sqlite3
from pathlib import Path

# ---------------------------
# Synthetic DB Generator
# ---------------------------
# This script creates a minimal SQLite database that contains just enough
# information to answer the question:
#     "What was total mainline operating expenses for 2014?"
#
# The table `mainline_fuel_stats` stores, per year:
#   - gallons (in millions)
#   - average_price_per_gallon (USD)
#   - aircraft_fuel_expense_millions (USD-millions)
#   - percent_total_operating_exp (percentage of total mainline operating
#     expenses that fuel represented)
#
# Total mainline operating expenses can therefore be obtained as:
#     operating_expenses = aircraft_fuel_expense_millions /
#                          (percent_total_operating_exp / 100)
# ---------------------------

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS mainline_fuel_stats (
            year INTEGER PRIMARY KEY,
            gallons_millions INTEGER,
            average_price_per_gallon REAL,
            aircraft_fuel_expense_millions REAL,
            percent_total_operating_exp REAL
        );
        """
    )
    con.commit()


def seed_data(con: sqlite3.Connection):
    data_rows = [
        # year, gallons (millions), avg price ($), aircraft fuel exp (millions $), % of total operating exp
        (2015, 3611, 1.72, 6226, 21.6),
        (2014, 3644, 2.91, 10592, 33.2),
    ]

    con.executemany(
        """
        INSERT OR REPLACE INTO mainline_fuel_stats
            (year, gallons_millions, average_price_per_gallon,
             aircraft_fuel_expense_millions, percent_total_operating_exp)
        VALUES (?, ?, ?, ?, ?);
        """,
        data_rows,
    )
    con.commit()


def main(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as con:
        create_schema(con)
        seed_data(con)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be generated.",
    )
    args = parser.parse_args()

    main(args.output)
