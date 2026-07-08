import argparse
import sqlite3
import os

"""
Synthetic DB Generator (fixed version)

Previous version accepted only `--output`; the evaluation harness, however, invokes
this script with `--db_path`.  The CLI below recognises **either** name so that
it works in both contexts.
"""

def _parse_args():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")

    # The evaluator may supply either --db_path or --output.  We accept both and
    # treat them as synonyms.  If *both* are supplied, --db_path wins (because
    # that is what the harness uses and we want to mirror that behaviour).
    parser.add_argument("--db_path", help="Destination path for the SQLite DB file")
    parser.add_argument("--output", help="(Alias for --db_path) destination path for the SQLite DB file")
    return parser.parse_args()


def create_schema(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_consumption (
            year INTEGER PRIMARY KEY,
            gallons INTEGER,
            avg_price_per_gallon REAL,
            aircraft_fuel_expense_mil REAL,
            percent_total_operating_expenses REAL  -- e.g., 23.6 means 23.6%
        );
        """
    )
    conn.commit()


def populate_data(conn):
    rows = [
        # year, gallons (millions), avg price, aircraft fuel expense (millions), percent of total operating expenses
        (2018, 4447, 2.23, 9896, 23.6),
        (2017, 4352, 1.73, 7510, 19.6),
        (2016, 4347, 1.42, 6180, 17.6),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO fuel_consumption
            (year, gallons, avg_price_per_gallon, aircraft_fuel_expense_mil, percent_total_operating_expenses)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    args = _parse_args()

    # Determine where to write the DB
    db_path = args.db_path or args.output or "synthetic_finance.db"

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


if __name__ == "__main__":
    main()
