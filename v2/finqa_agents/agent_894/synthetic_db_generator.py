import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic Database Generator
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains exactly the
# information required to compute the portion of Entergy's total generating
# capability that comes from nuclear stations.
# -----------------------------------------------------------------------------
# Schema overview
#  1. company_capability
#       - company                 TEXT  (primary key)
#       - total_capability_mw     REAL
#       - nuclear_capability_mw   REAL
# -----------------------------------------------------------------------------
# Each row represents one of the utility operating companies (plus System
# Energy) and their corresponding total and nuclear dependable load carrying
# capability as of the snapshot date.
# -----------------------------------------------------------------------------

def build_database(db_path: Path) -> None:
    """Create the SQLite database and populate it with synthetic data."""
    # Ensure the parent directory exists.
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect to (or create) the SQLite database.
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()

        # Drop the table if it already exists to enable idempotent runs.
        cursor.execute("DROP TABLE IF EXISTS company_capability")

        # Create the table.
        cursor.execute(
            """
            CREATE TABLE company_capability (
                company TEXT PRIMARY KEY,
                total_capability_mw REAL NOT NULL,
                nuclear_capability_mw REAL NOT NULL
            )
            """
        )

        # Data derived from the scenario's table.
        data = [
            ("entergy arkansas", 4774, 1823),
            ("entergy gulf states louisiana", 3317, 974),
            ("entergy louisiana", 5424, 1159),
            ("entergy mississippi", 3229, 0),
            ("entergy new orleans", 764, 0),
            ("entergy texas", 2538, 0),
            ("system energy", 1071, 1071),
        ]

        cursor.executemany(
            "INSERT INTO company_capability (company, total_capability_mw, nuclear_capability_mw) VALUES (?, ?, ?)",
            data,
        )

        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for Entergy capability question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    build_database(Path(args.output))


if __name__ == "__main__":
    main()
