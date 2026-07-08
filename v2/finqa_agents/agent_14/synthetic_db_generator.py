import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Finance Database Generator (minimal version)
# ---------------------------------------------------------------------------
# This script builds a small SQLite database that stores revenue breakdown
# for the firm’s Investing & Lending segment.  The structure has been kept
# intentionally relational (two tables) so that more complex, multi‐hop tool
# chains can be layered on top during later augmentation steps.
# ---------------------------------------------------------------------------

DATA = {
    2012: {
        "equity securities": 2800,
        "debt securities and loans": 1850,
        "other": 1241,
        "total net revenues": 5891,
    },
    2013: {
        "equity securities": 3930,
        "debt securities and loans": 1947,
        "other": 1141,
        "total net revenues": 7018,
    },
    2014: {
        "equity securities": 3813,
        "debt securities and loans": 2165,
        "other": 847,
        "total net revenues": 6825,
    },
}


def build_database(db_path: Path):
    """Create and populate the SQLite database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables if they exist for idempotency
    cur.execute("DROP TABLE IF EXISTS revenues")
    cur.execute("DROP TABLE IF EXISTS categories")

    # Create schema
    cur.execute(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )

    # Insert categories
    category_id_map = {}
    for year_dict in DATA.values():
        for category_name in year_dict.keys():
            if category_name not in category_id_map:
                cur.execute("INSERT INTO categories(name) VALUES (?)", (category_name,))
                category_id_map[category_name] = cur.lastrowid

    # Insert revenues
    for year, year_dict in DATA.items():
        for category_name, amount in year_dict.items():
            cur.execute(
                "INSERT INTO revenues (category_id, year, amount_millions) VALUES (?, ?, ?)",
                (category_id_map[category_name], year, float(amount)),
            )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
