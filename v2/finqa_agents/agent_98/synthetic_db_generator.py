import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create the synthetic finance database with the contractual obligations data
    that are necessary to answer the question:  
    "Operating leases are what percent of total obligations?".
    """

    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create a table that holds every obligation line item (amounts in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            amount REAL NOT NULL
        )
        """
    )

    # 2. Populate the table with the rows that appear in the contractual obligations table
    obligations_rows = [
        ("term loan", 1703.4),
        ("kelway term loan", 90.9),
        ("senior notes due 2022", 852.0),
        ("senior notes due 2023", 735.1),
        ("senior notes due 2024", 859.7),
        ("operating leases", 143.2),
        ("asset retirement obligations", 1.8),
        # We explicitly store the total to make it retrievable in a single hop.
        ("total", 4386.1),
    ]

    cur.executemany(
        "INSERT INTO obligations (category, amount) VALUES (?, ?)",
        obligations_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for the contractual obligations scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite database will be created.")
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)


if __name__ == "__main__":
    main()
