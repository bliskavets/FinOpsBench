import argparse
import sqlite3

# Data extracted from the scenario (amounts are stated in thousands)
DATA = [
    # year, amount_thousands (positive -> receivable, negative -> payable)
    (2011, 63191),
    (2010, 13672),
    (2009, 69317),
    (2008, -50794),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A single table is enough for this basic version
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS money_pool_balances (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO money_pool_balances (year, amount_thousands) VALUES (?, ?);",
        DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()