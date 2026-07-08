import argparse
import sqlite3
from pathlib import Path

"""
This script generates a very small SQLite database that contains just the
information required to answer the question:
    "In 2011 what was the ratio of the income tax benefit to the increase in the net income?"

Two tables are created:
1. net_income_changes
   Columns:
       id              INTEGER PRIMARY KEY
       year            INTEGER NOT NULL
       increase_mm     REAL    NOT NULL   -- Increase in net income, in millions

2. income_tax_benefits
   Columns:
       id              INTEGER PRIMARY KEY
       year            INTEGER NOT NULL
       benefit_mm      REAL    NOT NULL   -- Income-tax benefit, in millions

For the 2011 fiscal year, the table rows are populated as follows (based on the
scenario narrative):
   net_income_changes : year = 2011, increase_mm = 242.5
   income_tax_benefits: year = 2011, benefit_mm  = 422.0

The database file is written to the path given by the --output CLI argument (by
default it will be "synthetic_finance.db").
"""

def generate_db(db_path: Path) -> None:
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they already exist (idempotency)
    cur.execute("DROP TABLE IF EXISTS net_income_changes;")
    cur.execute("DROP TABLE IF EXISTS income_tax_benefits;")

    # Create schema
    cur.execute(
        """
        CREATE TABLE net_income_changes (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            increase_mm  REAL    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE income_tax_benefits (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            benefit_mm  REAL    NOT NULL
        );
        """
    )

    # Insert the synthetic data for 2011 derived from the scenario description
    cur.execute(
        "INSERT INTO net_income_changes (year, increase_mm) VALUES (?, ?);",
        (2011, 242.5),
    )

    cur.execute(
        "INSERT INTO income_tax_benefits (year, benefit_mm) VALUES (?, ?);",
        (2011, 422.0),
    )

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))


if __name__ == "__main__":
    main()
