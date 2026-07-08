import argparse
import sqlite3
import os


def create_purchase_commitments_table(conn):
    """Create and populate the purchase_commitments table."""
    cursor = conn.cursor()

    # Drop the table if it already exists (to make the script idempotent)
    cursor.execute("DROP TABLE IF EXISTS purchase_commitments")

    # Create the table
    cursor.execute(
        """
        CREATE TABLE purchase_commitments (
            year_bucket TEXT PRIMARY KEY,  -- e.g., 2016, 2017, 2018, 2019, 2020, thereafter
            amount_millions REAL          -- dollar amount in millions
        );
        """
    )

    # Data extracted from the scenario (in millions)
    commitments_data = [
        ("2016", 95.3),
        ("2017", 60.3),
        ("2018", 28.0),
        ("2019", 28.0),
        ("2020", 23.4),
        ("thereafter", 77.0),
    ]

    cursor.executemany(
        "INSERT INTO purchase_commitments (year_bucket, amount_millions) VALUES (?, ?);",
        commitments_data,
    )
    conn.commit()


def create_totals_table(conn):
    """Create a helper table with the grand total of purchase commitments."""
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS commitments_total")
    cursor.execute(
        """
        CREATE TABLE commitments_total (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            total_millions REAL
        );
        """
    )

    # Only one row with the grand total (from the scenario)
    total_amount = 312.0  # in millions
    cursor.execute(
        "INSERT INTO commitments_total (id, total_millions) VALUES (1, ?);",
        (total_amount,),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for purchase commitments scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure the directory for the DB exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Connect (this will create the DB file if it doesn't exist)
    conn = sqlite3.connect(args.output)

    # Build schema and insert data
    create_purchase_commitments_table(conn)
    create_totals_table(conn)

    conn.close()
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
