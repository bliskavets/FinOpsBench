import argparse
import sqlite3


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the scenario."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_useful_lives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_category TEXT NOT NULL UNIQUE,
            useful_life_years INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the values extracted from the scenario."""
    data = [
        ("purchased technology", 6),
        ("customer contracts and relationships", 10),
        ("trademarks", 8),
        ("acquired rights to use technology", 8),
        ("localization", 1),
        ("other intangibles", 3),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO intangible_useful_lives (asset_category, useful_life_years) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main(output_path: str):
    # Create SQLite DB and populate it
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored.")
    args = parser.parse_args()

    main(args.output)