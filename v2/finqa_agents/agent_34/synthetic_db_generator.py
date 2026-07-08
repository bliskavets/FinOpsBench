import argparse
import sqlite3
from pathlib import Path

"""
This script creates a **minimal** synthetic SQLite database that contains all the
information required to compute the percentage growth for
"The Priceline Group Inc." between 2014 and 2015.

Schema (simple version):
----------------------------------------------------------
company_performance
    year            INTEGER
    company_name    TEXT
    index_value     REAL
    PRIMARY KEY (year, company_name)
----------------------------------------------------------
Only the rows that are strictly necessary for answering the target question are
inserted.  Later (in the augmented generator) we will extend the schema and
populate it with distracting data.
"""

data = [
    # year, company_name, index_value
    (2010, "The Priceline Group Inc.", 100.00),
    (2011, "The Priceline Group Inc.", 117.06),
    (2012, "The Priceline Group Inc.", 155.27),
    (2013, "The Priceline Group Inc.", 290.93),
    (2014, "The Priceline Group Inc.", 285.37),
    (2015, "The Priceline Group Inc.", 319.10),
]

def create_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Drop the table if it exists to guarantee idempotency
        cur.execute("DROP TABLE IF EXISTS company_performance")
        cur.execute(
            """
            CREATE TABLE company_performance (
                year INTEGER NOT NULL,
                company_name TEXT NOT NULL,
                index_value REAL NOT NULL,
                PRIMARY KEY (year, company_name)
            )
            """
        )

        cur.executemany(
            "INSERT INTO company_performance (year, company_name, index_value) VALUES (?, ?, ?)",
            data,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB with company performance data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )

    args = parser.parse_args()
    create_db(Path(args.output))


if __name__ == "__main__":
    main()
