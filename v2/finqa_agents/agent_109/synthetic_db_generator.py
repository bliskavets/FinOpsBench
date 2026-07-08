import argparse
import sqlite3
from pathlib import Path

# Values taken from the scenario description. Keeping them hard-coded here is
# acceptable because the generator represents the *ground-truth* database an
# agent will later query only through abstracted tools.
FUEL_HEDGES_DATA = [
    # year, gallons_hedged, weighted_average_contract_price_per_gallon
    (2014, 27_000_000, 3.81),
    (2015, 18_000_000, 3.74),
    (2016, 12_000_000, 3.68),
]


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_hedges (
            year INTEGER PRIMARY KEY,
            gallons_hedged INTEGER NOT NULL,
            weighted_avg_contract_price REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO fuel_hedges (year, gallons_hedged, weighted_avg_contract_price) VALUES (?, ?, ?);",
        FUEL_HEDGES_DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for fuel hedges question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # make sure we start fresh

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()