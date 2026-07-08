import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
===================================
Creates a *richer* SQLite database than the minimal version used for the
simple environment.  The goal is to add schema complexity, extra tables and
extraneous rows so that an agent must choose the right abstractions/tools to
arrive at the correct answer.

Schema Overview
---------------
1. financial_statement_items  – Stores various annual statement line-items
   (amounts saved in *millions* of USD to force unit conversion later).
   Columns:  year INTEGER, item TEXT, amount_million REAL, PRIMARY KEY(year,item).

2. turnover_assumptions       – Contains assorted inventory / receivable
   turnover rates that might be used in different analyses (only one of which
   – 4.0 turns – is relevant for the current task).
   Columns: id INTEGER PK, description TEXT, turns_per_year REAL.

3. business_segments          – Irrelevant noise table defining fictional
   operating segments (not required for the answer but good for distraction).
   Columns: segment_id INTEGER PK, name TEXT.

4. segment_receivables        – Segment-level receivable collections per year
   (also in millions).  Again, not needed for the final calculation but
   realistic and potentially misleading.
   Columns: segment_id INTEGER, year INTEGER, amount_million REAL.

Only the combination of financial_statement_items (item = 'receivables_collected')
for year 2011 and the turnover_assumptions row containing 4.0 turns are needed
for the correct solution, but the presence of the other tables / rows makes the
DB less trivial.
"""


def seed_financial_items(cur):
    """Populate *financial_statement_items* with several items and years."""
    items = [
        # year, item, amount in *millions*
        (2009, "receivables_collected", 14700),   # 14.7 billion
        (2009, "revenue",                 41700),
        (2010, "receivables_collected", 16300),   # 16.3 billion
        (2010, "revenue",                 43950),
        (2011, "receivables_collected", 18800),   # 18.8 billion  <-- critical row
        (2011, "revenue",                 46200),
        # some extra noise rows
        (2011, "capex",                    3500),
        (2012, "receivables_collected", 19400),
        (2012, "revenue",                 50300),
    ]
    cur.executemany(
        "INSERT INTO financial_statement_items (year, item, amount_million) VALUES (?,?,?)",
        items,
    )


def seed_turnover_assumptions(cur):
    """Insert multiple turnover assumptions so the correct one must be picked."""
    assumptions = [
        (1, "Industry standard inventory turnover", 6.0),
        (2, "Slow moving heavy equipment turnover", 2.5),
        (3, "Railroad receivable turnover – conservative", 4.0),  # needed
        (4, "E-commerce receivable turnover", 8.0),
    ]
    cur.executemany(
        "INSERT INTO turnover_assumptions (id, description, turns_per_year) VALUES (?,?,?)",
        assumptions,
    )


def seed_business_segments(cur):
    segments = [
        (10, "Intermodal"),
        (20, "Agricultural Products"),
        (30, "Energy"),
    ]
    cur.executemany(
        "INSERT INTO business_segments (segment_id, name) VALUES (?,?)", segments)

    # create some random segment receivable data (noise)
    rows = []
    for year in [2009, 2010, 2011, 2012]:
        for seg_id, _ in segments:
            # Make numbers roughly add up to total but not perfectly – extra confusion.
            amount = random.uniform(2000, 8000)  # millions
            rows.append((seg_id, year, round(amount, 1)))
    cur.executemany(
        "INSERT INTO segment_receivables (segment_id, year, amount_million) VALUES (?,?,?)",
        rows,
    )


def create_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables so script is idempotent during testing.
    cur.executescript(
        """
        DROP TABLE IF EXISTS financial_statement_items;
        DROP TABLE IF EXISTS turnover_assumptions;
        DROP TABLE IF EXISTS business_segments;
        DROP TABLE IF EXISTS segment_receivables;
        """
    )

    # Create tables.
    cur.execute(
        """CREATE TABLE financial_statement_items (
                year INTEGER NOT NULL,
                item TEXT NOT NULL,
                amount_million REAL NOT NULL,
                PRIMARY KEY (year, item)
            )"""
    )

    cur.execute(
        """CREATE TABLE turnover_assumptions (
                id INTEGER PRIMARY KEY,
                description TEXT NOT NULL,
                turns_per_year REAL NOT NULL
            )"""
    )

    cur.execute(
        """CREATE TABLE business_segments (
                segment_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL
            )"""
    )

    cur.execute(
        """CREATE TABLE segment_receivables (
                segment_id INTEGER NOT NULL,
                year INTEGER NOT NULL,
                amount_million REAL NOT NULL,
                FOREIGN KEY(segment_id) REFERENCES business_segments(segment_id)
            )"""
    )

    # Seed data
    seed_financial_items(cur)
    seed_turnover_assumptions(cur)
    seed_business_segments(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file")
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)
    print(f"Augmented synthetic database created at {db_path}")


if __name__ == "__main__":
    main()
