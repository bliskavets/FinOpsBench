import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: str):
    """Create a synthetic finance database with minimal data necessary to
    compute the ratio of securities borrowed to securities loaned in 2008.
    The database will contain a single table `collateralized_financings`.
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to allow re-generation without errors
    cur.execute("DROP TABLE IF EXISTS collateralized_financings")

    # Create schema
    cur.execute(
        """
        CREATE TABLE collateralized_financings (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            category        TEXT    NOT NULL,
            amount_millions REAL    NOT NULL
        )
        """
    )

    # Insert the key rows for 2008
    data_2008 = [
        (2008, "securities purchased under resale agreements", 200_265),
        (2008, "securities borrowed", 124_000),
        (2008, "securities sold under repurchase agreements", 174_456),
        (2008, "securities loaned", 6_077),
    ]

    # A couple of distractor / comparison rows for 2007 (not required but realistic)
    data_2007 = [
        (2007, "securities purchased under resale agreements", 169_305),
        (2007, "securities borrowed", 84_184),
        (2007, "securities sold under repurchase agreements", 126_098),
        (2007, "securities loaned", 10_922),
    ]

    cur.executemany(
        "INSERT INTO collateralized_financings (year, category, amount_millions) VALUES (?, ?, ?)",
        data_2008 + data_2007,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance SQLite database needed for the task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
