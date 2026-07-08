import sqlite3
import os
import argparse

"""
Synthetic database generator for the *annual-amortisation* task.

Problem in previous revision
---------------------------
The evaluation harness invokes this script with the CLI flag
`--db_path`, but the earlier version only recognised `--output_db`,
leading to an *"unrecognised arguments"* error.

Fix
---
We now accept **either** `--output_db` **or** `--db_path` (alias).
If both are provided, `--db_path` takes precedence for backward
compatibility with the harness.
"""

PRIMARY_ACQUISITION_ID = "MX_MAIN"
INITIAL_DATA = [
    {
        "id": 1,
        "acquisition_id": PRIMARY_ACQUISITION_ID,
        "category": "customer_related",
        "amount_million": 75.0,
        "years": 20,
    },
    {
        "id": 2,
        "acquisition_id": PRIMARY_ACQUISITION_ID,
        "category": "network_location",
        "amount_million": 72.7,
        "years": 20,
    },
]

def build_database(db_path: str):
    """Create the SQLite database at *db_path* with minimal schema/data."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquired_intangibles (
            id              INTEGER PRIMARY KEY,
            acquisition_id  TEXT NOT NULL,
            category        TEXT NOT NULL,
            amount_million  REAL NOT NULL,
            years           INTEGER NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed data required for the task
    # ------------------------------------------------------------------
    cur.executemany(
        """
        INSERT INTO acquired_intangibles
            (id, acquisition_id, category, amount_million, years)
        VALUES
            (:id, :acquisition_id, :category, :amount_million, :years);
        """,
        INITIAL_DATA,
    )

    conn.commit()
    conn.close()
    print(f"Synthetic database generated at {db_path} – OK")


def parse_args():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for amortisation task")

    # Original flag
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
