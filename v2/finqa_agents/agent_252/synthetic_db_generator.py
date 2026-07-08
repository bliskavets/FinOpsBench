import argparse
import sqlite3

# Data taken from the scenario’s table (values are already in millions)
DATA_ROWS = [
    ("cash performance bonds", 3717.0, 5834.6),
    ("cash guaranty fund contributions", 231.8, 102.6),
    ("cross-margin arrangements", 79.7, 10.6),
    ("performance collateral for delivery", 10.0, 34.1),
    ("total", 4038.5, 5981.9),
]

def create_db(db_path: str):
    """Create a sqlite database with the minimal schema required to answer the question."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (so script is idempotent)
    cur.execute("DROP TABLE IF EXISTS cash_balances")

    # Create table
    cur.execute(
        """
        CREATE TABLE cash_balances (
            item TEXT PRIMARY KEY,
            amount_2010 REAL,
            amount_2009 REAL
        )
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO cash_balances (item, amount_2010, amount_2009) VALUES (?,?,?)",
        DATA_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
