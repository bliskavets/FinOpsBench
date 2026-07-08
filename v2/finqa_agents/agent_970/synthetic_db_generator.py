import argparse
import sqlite3
from pathlib import Path

"""Synthetic DB Generator for the business-combination scenario.
Creates a minimal SQLite database that stores acquisitions and the
corresponding breakdown of intangible assets.  This information is
sufficient (but not excessive) for computing the percentage that
customer-relationship intangibles represent of total acquired
intangibles for the Sigma-C acquisition described in the scenario.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Acquisitions master table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            name               TEXT NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            total_intangibles  REAL    NOT NULL   -- in millions USD
        );
        """
    )

    # Detailed breakdown of intangible assets acquired in each acquisition
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL REFERENCES acquisitions(id),
            asset_type     TEXT    NOT NULL,     -- e.g. Existing Technology
            value_millions REAL    NOT NULL      -- monetary value in millions USD
        );
        """
    )

    conn.commit()


def populate_sigma_c(conn: sqlite3.Connection):
    """Insert the Sigma-C acquisition and its intangible-asset breakdown."""

    cur = conn.cursor()

    # 1) Insert the acquisition header row
    cur.execute(
        """INSERT INTO acquisitions (name, fiscal_year, total_intangibles)
               VALUES (?, ?, ?);""",
        ("Sigma-C", 2006, 6.0),
    )
    acquisition_id = cur.lastrowid

    # 2) Insert the detailed intangible asset rows
    breakdown = [
        ("Existing Technology", 3.9),
        ("Customer Relationships", 1.9),
        ("Trade Names", 0.2),
    ]
    cur.executemany(
        """INSERT INTO intangible_assets (acquisition_id, asset_type, value_millions)
               VALUES (?, ?, ?);""",
        [(acquisition_id, asset_type, value) for asset_type, value in breakdown],
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite database
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_sigma_c(conn)
    finally:
        conn.close()

    print(f"Synthetic database successfully generated at: {db_path}")


if __name__ == "__main__":
    main()
