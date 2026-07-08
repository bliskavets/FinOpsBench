import argparse
import sqlite3
from pathlib import Path

def create_financials_table(conn):
    cur = conn.cursor()
    # Drop the table if it already exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS space_systems_financials;")
    # Create table with several columns even if not all are required for the final answer
    cur.execute(
        """
        CREATE TABLE space_systems_financials (
            year INTEGER PRIMARY KEY,
            net_sales_mil INTEGER,
            operating_profit_mil INTEGER,
            operating_margin_pct REAL,
            backlog_mil INTEGER
        );
        """
    )
    conn.commit()


def insert_sample_rows(conn):
    rows = [
        # year, net_sales (in millions), operating_profit (in millions), margin %, backlog (in millions)
        (2013, 7958, 1045, 13.1, 20500),
        (2012, 8347, 1083, 13.0, 18100),
        (2011, 8161, 1063, 13.0, 16000),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO space_systems_financials VALUES (?,?,?,?,?);",
        rows,
    )
    conn.commit()


def generate_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_financials_table(conn)
        insert_sample_rows(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for space systems example.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database file")
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_db(db_path)
    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
