import sqlite3
import argparse
from pathlib import Path


def create_db(db_path: str):
    """Create an SQLite database with a single table that stores weighted-average useful lives
    of various intangible asset categories. Only the information required to answer the
    task question is inserted, but some additional rows are provided as distractors so
    that a reasoning chain is still required.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotent generation)
    cur.execute("DROP TABLE IF EXISTS intangible_useful_lives")

    # Create the table
    cur.execute(
        """
        CREATE TABLE intangible_useful_lives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name TEXT NOT NULL,
            useful_life_years INTEGER NOT NULL
        )
        """
    )

    # Core data extracted from the scenario’s markdown table
    rows = [
        ("purchased technology", 6),
        ("customer contracts and relationships", 10),
        ("trademarks", 8),
        ("acquired rights to use technology", 8),
        ("localization", 1),
        ("other intangibles", 3),
    ]

    cur.executemany(
        "INSERT INTO intangible_useful_lives (asset_name, useful_life_years) VALUES (?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
