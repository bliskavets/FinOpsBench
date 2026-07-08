import argparse
import sqlite3
import os

# Constants for the synthetic data based on the scenario description
data_rows = [
    # segment, year, amount (in millions)
    ("products_and_systems_integration", 2018, 5100),
    ("products_and_systems_integration", 2017, 4513),
    ("services_and_software",            2018, 2243),
    ("services_and_software",            2017, 1867),
    ("total_net_sales",                  2018, 7343),
    ("total_net_sales",                  2017, 6380),
]

def create_database(path: str):
    # remove existing DB if present to guarantee a fresh build
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schemas
    cur.execute(
        """
        CREATE TABLE net_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            UNIQUE(segment, year)
        );
        """
    )

    # Insert synthetic rows that are strictly required for answering the question
    cur.executemany(
        "INSERT INTO net_sales (segment, year, amount_millions) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be generated.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
