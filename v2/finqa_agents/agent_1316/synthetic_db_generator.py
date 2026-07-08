import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that models the disclosure table
# for equity investments that is required to answer the question:
# "In 2012 what was the ratio of the BM&FBOVESPA S.A. fair value to the cost
# basis?"
#
# Only the information needed to compute that ratio is stored in the database.
# -----------------------------------------------------------------------------

EQUITY_ROWS_2012 = [
    {
        "name": "bm&fbovespa s.a .",
        "year": 2012,
        "cost_basis_millions": 262.9,
        "fair_value_millions": 690.6,
        "carrying_value_millions": 690.6,
        "unrealized_gain_net_of_tax_millions": 271.4,
    },
    {
        "name": "bolsa mexicana de valores s.a.b . de c.v .",
        "year": 2012,
        "cost_basis_millions": 17.3,
        "fair_value_millions": 29.3,
        "carrying_value_millions": 29.3,
        "unrealized_gain_net_of_tax_millions": 7.6,
    },
    {
        "name": "imarex asa",
        "year": 2012,
        "cost_basis_millions": 1.8,
        "fair_value_millions": 1.8,
        "carrying_value_millions": 1.8,
        "unrealized_gain_net_of_tax_millions": 1.1,
    },
]

def create_schema(connection: sqlite3.Connection):
    """Create the schema for the synthetic finance database."""
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            year INTEGER NOT NULL,
            cost_basis_millions REAL NOT NULL,
            fair_value_millions REAL NOT NULL,
            carrying_value_millions REAL NOT NULL,
            unrealized_gain_net_of_tax_millions REAL NOT NULL
        );
        """
    )
    connection.commit()


def populate_data(connection: sqlite3.Connection):
    """Populate the table with the 2012 disclosure numbers."""
    cursor = connection.cursor()

    insert_query = (
        """INSERT INTO equity_investments (
                name,
                year,
                cost_basis_millions,
                fair_value_millions,
                carrying_value_millions,
                unrealized_gain_net_of_tax_millions
            ) VALUES (?, ?, ?, ?, ?, ?);"""
    )

    for row in EQUITY_ROWS_2012:
        cursor.execute(
            insert_query,
            (
                row["name"],
                row["year"],
                row["cost_basis_millions"],
                row["fair_value_millions"],
                row["carrying_value_millions"],
                row["unrealized_gain_net_of_tax_millions"],
            ),
        )
    connection.commit()


def build_database(db_path: Path):
    """Create and populate the SQLite database at the given path."""
    # Ensure parent directories exist
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database file will be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()