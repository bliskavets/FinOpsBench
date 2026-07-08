import argparse
import sqlite3
import os

# Data extracted from the scenario table
INTANGIBLE_ASSETS_DATA = [
    ("purchased technology", 6),
    ("customer contracts and relationships", 10),
    ("trademarks", 8),
    ("acquired rights to use technology", 8),
    ("localization", 1),
    ("other intangibles", 3)
]

def create_database(db_path: str):
    """Create a SQLite database containing the intangible assets table and populate it."""
    # Ensure any pre-existing DB is removed for a clean build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE intangible_assets (
            category TEXT PRIMARY KEY,
            weighted_average_useful_life REAL NOT NULL
        );
        """
    )

    # Populate the table with the synthetic data
    cur.executemany(
        "INSERT INTO intangible_assets (category, weighted_average_useful_life) VALUES (?, ?);",
        INTANGIBLE_ASSETS_DATA
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Adobe intangible assets scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)

    print(f"Synthetic finance database created at {args.output}")


if __name__ == "__main__":
    main()