import argparse
import sqlite3


def create_database(db_path: str):
    """Creates a minimal SQLite database containing Visa EIP option pricing information
    that is sufficient to answer the question about percent change from 2015 to 2016.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so that the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS option_pricing;")

    # Create the table.
    cur.execute(
        """
        CREATE TABLE option_pricing (
            year INTEGER PRIMARY KEY,
            fair_value_per_option REAL
        );
        """
    )

    # Insert the rows needed for the calculation.
    pricing_rows = [
        (2014, 11.03),  # included for completeness
        (2015, 12.04),
        (2016, 15.01),
    ]
    cur.executemany(
        "INSERT INTO option_pricing (year, fair_value_per_option) VALUES (?, ?);",
        pricing_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for Visa EIP option pricing.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()