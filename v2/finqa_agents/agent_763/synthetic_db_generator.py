import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator (step 2)

Creates the minimal SQLite schema required to answer the question:
"What was the change between September 29 2007 and September 30 2006 of the
company’s cash, cash equivalents, and short-term investments that were held by
foreign subsidiaries and based in U.S.-dollar-denominated holdings (in
billions)?"

The query can be answered from a single table `foreign_cash_holdings` with the
columns:
    date                TEXT   (ISO formatted date e.g. 2007-09-29)
    amount_billion      REAL   (cash held abroad in billions of USD)

Rows inserted (derived from the narrative in the scenario):
    2007-09-29   6.5
    2006-09-30   4.1

If you need to regenerate the DB, run:
    python synthetic_db_generator.py --output synthetic_finance.db
"""

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)

    # Remove existing DB to make the script idempotent.
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema creation
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE foreign_cash_holdings (
            date TEXT PRIMARY KEY,
            amount_billion REAL NOT NULL
        )
        """
    )

    # ---------------------------------------------------------------------
    # Data insertion (values taken from the scenario description)
    # ---------------------------------------------------------------------
    data_rows = [
        ("2007-09-29", 6.5),
        ("2006-09-30", 4.1),
    ]
    cur.executemany(
        "INSERT INTO foreign_cash_holdings (date, amount_billion) VALUES (?, ?)",
        data_rows,
    )

    conn.commit()
    conn.close()

    print(f"Synthetic DB created at: {db_path}")


if __name__ == "__main__":
    main()
