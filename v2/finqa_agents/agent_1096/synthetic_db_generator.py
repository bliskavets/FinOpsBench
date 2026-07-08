import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Create a tiny SQLite database that stores the year‐over‐year net income changes
    described in the scenario. The numbers are expressed in millions of dollars.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop if exists to enable idempotent runs
    cur.execute("DROP TABLE IF EXISTS net_income_changes")

    # Schema: year_a is the earlier year, year_b is the later year
    cur.execute(
        """
        CREATE TABLE net_income_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_a INTEGER NOT NULL,
            year_b INTEGER NOT NULL,
            change_million REAL NOT NULL  -- positive = increase, negative = decrease
        )
        """
    )

    # Insert only the rows strictly required to answer the question
    data = [
        # 2015 compared to 2014 : +13.9 million
        (2014, 2015, 13.9),
        # 2016 compared to 2015 : +3.9 million
        (2015, 2016, 3.9),
    ]
    cur.executemany(
        "INSERT INTO net_income_changes (year_a, year_b, change_million) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
