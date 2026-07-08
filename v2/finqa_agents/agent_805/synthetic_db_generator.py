import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create a small sqlite database containing the minimal financial figures 
    required to answer the question about Space Systems net sales.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (for idempotency when re-running the generator)
    cur.execute("DROP TABLE IF EXISTS space_systems_financials")

    # Simple schema – more tables / complexity will be added in the augmented version
    cur.execute(
        """
        CREATE TABLE space_systems_financials (
            year INTEGER PRIMARY KEY,
            net_sales_millions INTEGER NOT NULL,
            operating_profit_millions INTEGER,
            backlog_millions INTEGER
        )
        """
    )

    # Rows taken from the scenario table (amounts already in millions)
    rows = [
        (2011, 8161, 1063, 16000),
        (2012, 8347, 1083, 18100),
        (2013, 7958, 1045, 20500),
    ]

    cur.executemany(
        "INSERT INTO space_systems_financials (year, net_sales_millions, operating_profit_millions, backlog_millions) VALUES (?,?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # remove existing file to start fresh

    create_database(db_path)


if __name__ == "__main__":
    main()
