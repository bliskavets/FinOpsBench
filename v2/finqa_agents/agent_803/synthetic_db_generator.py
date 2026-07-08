import argparse
import sqlite3
from pathlib import Path


def build_database(db_path: Path):
    """Create a minimal SQLite database capturing the information needed to
    compute the percent change in *average* certificates of deposit (CDs)
    excluded from client-deposit figures between 2013 and 2014.

    Schema
    ------
    cds_exclusions
        year            INTEGER  -- calendar year
        cds_type        TEXT     -- 'average', 'period_end', etc.
        amount_billion  REAL     -- amount excluded (in billions of USD)
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1️⃣  Create table -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cds_exclusions (
            year            INTEGER NOT NULL,
            cds_type        TEXT    NOT NULL,
            amount_billion  REAL    NOT NULL,
            PRIMARY KEY (year, cds_type)
        );
        """
    )

    # 2️⃣  Populate with the two figures we actually need --------------------
    data = [
        (2014, "average", 6.87),  # average CDs excluded for 2014 (in billions)
        (2013, "average", 2.50),  # average CDs excluded for 2013 (in billions)
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO cds_exclusions (year, cds_type, amount_billion) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        type=Path,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
