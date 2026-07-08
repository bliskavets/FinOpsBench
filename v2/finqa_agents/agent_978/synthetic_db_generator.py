import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator for the "Citigroup subsidiary trusts obligations"
# ---------------------------------------------------------------------------
#
# The database is kept intentionally **minimal** – it contains only the data that
# are strictly necessary to answer the question:
#     "In 2011 what was the percent of the subsidiary trusts’ obligations
#      guaranteed by Citigroup attributable to the bank?"
#
# The calculation requires two numbers for year 2011:
#   1. Obligations attributable to the Bank         →  35,066 (in millions)
#   2. Total obligations of subsidiary trusts       →  71,473 (in millions)
#
# To model this, we create a single table `obligations` whose rows are
# (entity, year, amount_millions).
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Creates the database schema (a single table in this simple version)."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,          -- e.g. 'bank', 'non-bank', 'total', ...
            year   INTEGER NOT NULL,       -- calendar year; we will encode the
                                           -- markdown column "thereafter" as 9999
            amount_millions REAL NOT NULL  -- obligations in millions of USD
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data extracted from the markdown table."""

    # Data taken directly from the markdown table in the scenario description.
    # The order of numbers corresponds to the years list below.
    years = [2011, 2012, 2013, 2014, 2015, 9999]  # 9999 encodes "thereafter"

    raw_rows = {
        "bank":           [35066, 38280,  8013,  7620,  6380, 17875],
        "non-bank":       [15213, 25950,  7858,  5187,  3416, 18381],
        "parent company": [21194, 30004, 21348, 19096, 12131, 88171],
        "total":          [71473, 94234, 37219, 31903, 21927,124427],
    }

    records = [
        (entity, yr, amt)
        for entity, amounts in raw_rows.items()
        for yr, amt in zip(years, amounts)
    ]

    conn.executemany(
        "INSERT INTO obligations (entity, year, amount_millions) VALUES (?, ?, ?);",
        records,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for Citigroup obligations question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    # Ensure parent directory exists
    output_path = Path(args.output)
    if not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite the database file
    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database generated at {output_path.resolve()}")


if __name__ == "__main__":
    main()