import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a **minimal** SQLite database that holds the information required to
answer the question "what percentage of the purchase price makes up goodwill?".

Database schema (very small on purpose):
    acquisition_components(
        component_name   TEXT PRIMARY KEY,
        amount           REAL                -- stored in absolute dollar value, negative values allowed
    )

Only the items directly needed for the computation are inserted, but a few extra
rows unrelated to the calculation are added so that the table looks a little
more realistic and is not trivially small (this already makes it possible to
create multi-hop reasoning chains later on).

The numbers correspond to the figures in the scenario:
    Goodwill                 29,405
    Total purchase price     42,418
    Other (distractor) rows  a handful of numbers that are *not* used in the
                             final percentage computation.
"""

DATA = [
    ("cash", 6406.0),
    ("accounts receivable", 2139.0),
    ("amortizable intangibles", 8330.0),
    ("goodwill", 29405.0),
    ("deferred tax assets net", 3410.0),
    ("other assets including investment in tradehelm", 1429.0),
    ("accounts payable accrued expenses and deferred revenue", -8701.0),
    ("total purchase price", 42418.0),
]


def build_database(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # drop if exists for idempotency
        cur.execute("DROP TABLE IF EXISTS acquisition_components;")
        cur.execute(
            """
            CREATE TABLE acquisition_components (
                component_name TEXT PRIMARY KEY,
                amount REAL NOT NULL
            );
            """
        )

        cur.executemany(
            "INSERT INTO acquisition_components (component_name, amount) VALUES (?, ?);",
            DATA,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
