import argparse
import sqlite3
from pathlib import Path

def create_revenues_table(cur):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenues (
            year INTEGER PRIMARY KEY,
            net_revenue_millions INTEGER -- value is in millions of USD
        );
        """
    )


def populate_core_data(cur):
    """Insert only the rows that are strictly required to answer the question."""
    core_rows = [
        (2013, 5524),  # 2013 net revenue (in millions)
        (2014, 5735),  # 2014 net revenue (in millions)
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO revenues(year, net_revenue_millions) VALUES(?, ?);",
        core_rows,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.parent.exists() is False:
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re)create the database
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Build schema and populate minimal data
    create_revenues_table(cur)
    populate_core_data(cur)

    conn.commit()
    conn.close()
    print(f"Synthetic database generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()
