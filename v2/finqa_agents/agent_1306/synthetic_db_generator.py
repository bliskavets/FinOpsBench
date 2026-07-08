import argparse
import sqlite3
from pathlib import Path

# Values extracted from the scenario description
DATA = [
    # year, diluted_shares_millions
    (2013, 326.5),
    (2014, 322.4),
    (2015, 314.7),
]

def build_db(db_path: Path):
    """Create a SQLite database with a single table that stores the weighted
    average common shares outstanding for diluted computations.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Ensure a clean build if the table already exists
    cur.execute("DROP TABLE IF EXISTS weighted_avg_shares_diluted")

    cur.execute(
        """
        CREATE TABLE weighted_avg_shares_diluted (
            year INTEGER PRIMARY KEY,
            diluted_shares_millions REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO weighted_avg_shares_diluted (year, diluted_shares_millions) VALUES (?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
