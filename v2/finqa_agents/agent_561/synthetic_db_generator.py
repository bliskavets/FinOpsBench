import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a tiny synthetic finance database that stores yearly goodwill & intangible balances.

    The table structure is intentionally minimal – it only contains the information
    required to compute the net change between two fiscal-year end balances.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Start with a clean slate in case the DB already exists from a previous run
    cur.execute("DROP TABLE IF EXISTS goodwill_balances;")

    cur.execute(
        """
        CREATE TABLE goodwill_balances (
            year INTEGER PRIMARY KEY,
            balance_thousands INTEGER NOT NULL
        );
        """
    )

    # Populate the table with the figures that appear in the scenario description
    balances = [
        (2010, 1_265_843),  # balance at October 31, 2010 (in thousands)
        (2011, 1_289_286),  # balance at October 31, 2011 (in thousands)
        (2012, 1_976_987),  # balance at October 31, 2012 (in thousands)
    ]
    cur.executemany("INSERT INTO goodwill_balances (year, balance_thousands) VALUES (?, ?);", balances)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for goodwill balances.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB should be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)
