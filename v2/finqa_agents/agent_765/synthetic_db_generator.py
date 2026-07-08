import argparse
import sqlite3


def create_database(db_path: str):
    """Create a small SQLite database holding the aircraft‐fuel statistics needed for the task."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (helps with re-runs during development)
    cur.execute("DROP TABLE IF EXISTS fuel_stats;")

    # Table capturing exactly the pieces of information required to answer the question
    cur.execute(
        """
        CREATE TABLE fuel_stats (
            year INTEGER PRIMARY KEY,
            gallons INTEGER,                     -- in millions of gallons
            avg_price_per_gallon REAL,           -- USD
            fuel_expense_mil REAL,               -- Aircraft fuel expense (USD millions)
            fuel_percent_of_opexp REAL           -- Fuel expense as % of total operating expenses
        );
        """
    )

    # Insert the three rows that are mentioned in the scenario
    rows = [
        (2018, 4447, 2.23, 9896, 23.6),
        (2017, 4352, 1.73, 7510, 19.6),
        (2016, 4347, 1.42, 6180, 17.6),
    ]
    cur.executemany(
        "INSERT INTO fuel_stats (year, gallons, avg_price_per_gallon, fuel_expense_mil, fuel_percent_of_opexp)\n         VALUES (?, ?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for aircraft fuel scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)