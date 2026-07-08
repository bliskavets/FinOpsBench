import argparse
import os
import sqlite3

# Data derived from the scenario description’s markdown table
PROPERTY_DATA = [
    # category, united_states, other_countries, total
    ("owned",  4530, 2417, 6947),
    ("leased", 1037, 1341, 2378),
    ("total",  5567, 3758, 9325),
]

def create_db(db_path: str):
    # Remove existing db if present to guarantee idempotence
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One simple table is enough at this stage
    cur.execute(
        """
        CREATE TABLE property_space (
            category TEXT PRIMARY KEY,
            united_states REAL,
            other_countries REAL,
            total REAL
        );
        """
    )

    cur.executemany(
        "INSERT INTO property_space (category, united_states, other_countries, total) VALUES (?, ?, ?, ?);",
        PROPERTY_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
