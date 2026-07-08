import argparse
import sqlite3
import os

# Data extracted from the markdown table contained in the scenario description
DATA = [
    # year, net_sales, operating_profit, operating_margin (in percent), backlog
    (2015, 15570, 1681, 10.8, 31800),
    (2014, 14920, 1649, 11.1, 27600),
    (2013, 14123, 1612, 11.4, 28000),
]

def create_db(db_path: str):
    # Ensure target directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if exists for idempotency
    cur.execute("DROP TABLE IF EXISTS aeronautics_operating_metrics")

    cur.execute(
        """
        CREATE TABLE aeronautics_operating_metrics (
            year INTEGER PRIMARY KEY,
            net_sales REAL,
            operating_profit REAL,
            operating_margin REAL, -- stored as percentage value, e.g., 10.8 means 10.8%
            backlog REAL
        )
        """
    )

    cur.executemany(
        "INSERT INTO aeronautics_operating_metrics (year, net_sales, operating_profit, operating_margin, backlog) VALUES (?, ?, ?, ?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be generated.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
