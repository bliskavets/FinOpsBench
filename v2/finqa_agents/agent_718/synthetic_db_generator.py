import argparse
import sqlite3
from pathlib import Path


def build_schema_and_seed(connection: sqlite3.Connection):
    cur = connection.cursor()

    # Table that mimics the preliminary purchase price allocation details
    cur.execute(
        """
        CREATE TABLE purchase_price_allocation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT UNIQUE NOT NULL,
            value_thousands INTEGER NOT NULL -- stored exactly as thousands of USD as in the disclosure
        )
        """
    )

    # Insert the rows that are relevant for the accounting footnote
    cur.executemany(
        """INSERT INTO purchase_price_allocation (item, value_thousands) VALUES (?,?)""",
        [
            ("non-current assets", 24460),
            ("property and equipment", 138959),
            ("intangible assets", 117990),  # customer-related and network location intangibles combined
            ("other non-current liabilities", -18195),
            ("goodwill", 47481),
        ],
    )

    # A more granular table that splits the intangible assets into the categories described in the narrative
    cur.execute(
        """
        CREATE TABLE intangible_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT UNIQUE NOT NULL,
            amount_millions REAL NOT NULL -- stored in millions of USD for readability in tools layer
        )
        """
    )

    cur.executemany(
        """INSERT INTO intangible_details (category, amount_millions) VALUES (?,?)""",
        [
            ("customer-related", 80.0),
            ("network location", 38.0),
        ],
    )

    # Table to map a high-level accounting policy such as useful life
    cur.execute(
        """
        CREATE TABLE amortization_policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_type TEXT UNIQUE NOT NULL,
            useful_life_years INTEGER NOT NULL
        )
        """
    )

    # For both categories, the company states a straight-line amortization over up to 20 years
    cur.executemany(
        """INSERT INTO amortization_policies (asset_type, useful_life_years) VALUES (?,?)""",
        [
            ("customer-related", 20),
            ("network location", 20),
        ],
    )

    connection.commit()


def create_synthetic_db(db_path: Path):
    """Create the sqlite database and populate it with synthetic data."""
    if db_path.exists():
        db_path.unlink()  # start from a clean slate every time the generator is run

    with sqlite3.connect(db_path) as conn:
        build_schema_and_seed(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic sqlite DB that mirrors the accounting disclosure details needed to answer the question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written.",
    )
    args = parser.parse_args()

    create_synthetic_db(Path(args.output))
