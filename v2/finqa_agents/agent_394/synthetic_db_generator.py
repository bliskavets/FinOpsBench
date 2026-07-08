import argparse
import sqlite3
import os


def create_synthetic_finance_db(db_path: str):
    """Create a minimal SQLite database that contains exactly the data
    necessary to answer the target question about cash received from shares
    purchased by employees in 2009.  
    The schema purposefully stays small for the initial (non-augmented) stage.
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow re-generation without errors
    cur.execute("DROP TABLE IF EXISTS employee_stock_purchases;")

    # Create a simple table capturing the yearly ESPP purchase data
    cur.execute(
        """
        CREATE TABLE employee_stock_purchases (
            year INTEGER PRIMARY KEY,
            shares_purchased INTEGER NOT NULL,
            weighted_avg_price REAL NOT NULL -- price per share in USD
        );
        """
    )

    # Insert the three rows we know from the scenario
    esp_data = [
        (2010, 75354, 34.16),
        (2009, 77509, 23.91),
        (2008, 55764, 30.08),
    ]

    cur.executemany(
        "INSERT INTO employee_stock_purchases (year, shares_purchased, weighted_avg_price) VALUES (?, ?, ?);",
        esp_data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)
