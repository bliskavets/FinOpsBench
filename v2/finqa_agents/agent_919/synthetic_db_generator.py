import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create SQLite database with the minimal schema required for the task.

    Table: commodity_position_reclass
        year INTEGER PRIMARY KEY
        net_loss_reclassified REAL  -- value is expressed in millions
    """

    # Remove existing database if it exists so that generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE commodity_position_reclass (
            year INTEGER PRIMARY KEY,
            net_loss_reclassified REAL
        );
        """
    )

    # Insert synthetic data for fiscal years 2017–2019
    data = [
        (2017, 32.0),   # Values are in millions
        (2018, 11.3),
        (2019, 10.0),
    ]
    cur.executemany(
        "INSERT INTO commodity_position_reclass (year, net_loss_reclassified) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()