import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
---------------------------------
Creates a minimal SQLite database that contains exactly the information
required to answer the question:
    "If HR Solutions generated 25% of total revenues, what were the total
     revenues for Aon in 2010 (in millions)?"

The schema purposefully mirrors a very small slice of the financial data
set: for each business segment and fiscal year we keep (i) the segment’s
absolute revenue and (ii) the percentage that revenue represents of the
company’s consolidated revenue.

Table created
-------------
segment_financials
    year        INTEGER
    segment     TEXT
    revenue_m   REAL    -- revenue in millions of USD
    share_pct   REAL    -- share of consolidated revenue (0-100 %)
PRIMARY KEY(year, segment)

Only one row is strictly necessary for the baseline environment:
    2010 | "HR Solutions" | 2111 | 25.0

An agent that can retrieve both `revenue_m` and `share_pct` for the HR
Solutions segment in 2010 can compute the company-wide revenue as

        total = revenue_m / (share_pct / 100)

The augmented generator written later will extend this schema with extra
complicating tables/rows, but this minimal version keeps things clean.
"""

def create_database(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS segment_financials")

    # Create schema
    cur.execute(
        """
        CREATE TABLE segment_financials (
            year        INTEGER NOT NULL,
            segment     TEXT    NOT NULL,
            revenue_m   REAL    NOT NULL,
            share_pct   REAL    NOT NULL,
            PRIMARY KEY (year, segment)
        );
        """
    )

    # Insert the single factual row needed to answer the question
    cur.execute(
        """
        INSERT INTO segment_financials (year, segment, revenue_m, share_pct)
        VALUES (?, ?, ?, ?)
        """,
        (2010, "HR Solutions", 2111.0, 25.0),
    )

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(Path(args.output))


if __name__ == "__main__":
    main()
