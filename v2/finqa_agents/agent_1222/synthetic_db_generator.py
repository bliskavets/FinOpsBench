import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a lightweight SQLite database that contains just enough structured
information to compute the answer to the question:

    "Of the December 2007 property purchase what was the percent of assets
     allocated to in-service real estate assets?"

Schema (minimal version):
    acquisitions (
        id                       INTEGER PRIMARY KEY,
        purchase_date            TEXT    -- ISO date string: YYYY-MM-DD
        description              TEXT,
        total_price_million      REAL,
        in_service_alloc_million REAL,
        undeveloped_alloc_million REAL,
        lease_intangible_million REAL,
        working_capital_million  REAL
    )

Only one relevant row is inserted (the December-2007 transaction).  Additional
rows will be added later in the augmented generator.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Recreate table to make script idempotent
    cur.execute("DROP TABLE IF EXISTS acquisitions;")

    cur.execute(
        """
        CREATE TABLE acquisitions (
            id                       INTEGER PRIMARY KEY,
            purchase_date            TEXT,
            description              TEXT,
            total_price_million      REAL,
            in_service_alloc_million REAL,
            undeveloped_alloc_million REAL,
            lease_intangible_million REAL,
            working_capital_million  REAL
        );
        """
    )

    # Insert the December 2007 property purchase described in the scenario
    dec_2007_row = (
        1,
        "2007-12-15",  # mid-December; exact day not material
        "Purchase of five industrial buildings and land in Seattle, Virginia and Houston",
        89.7,
        64.1,
        20.0,
        5.4,
        round(89.7 - 64.1 - 20.0 - 5.4, 2)  # Remaining working-capital allocation (≈0.2)
    )

    cur.execute(
        """
        INSERT INTO acquisitions (
            id, purchase_date, description, total_price_million,
            in_service_alloc_million, undeveloped_alloc_million,
            lease_intangible_million, working_capital_million
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """,
        dec_2007_row,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for acquisition scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()
