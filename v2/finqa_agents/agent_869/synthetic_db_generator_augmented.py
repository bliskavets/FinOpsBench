import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script produces a *richer* synthetic SQLite database than the minimal
version.  Several additional tables and many more rows are inserted to force an
agent to reason through indirections and to cope with distracting – yet
plausible – data.

Schema (high-level):

1. categories
   id INTEGER PK
   name TEXT UNIQUE               e.g. "property and casualty insurance subsidiaries"
   sector TEXT                    e.g. "Insurance"
   notes TEXT                     free-form

2. fiscal_years
   year INTEGER PRIMARY KEY       Calendar year
   description TEXT               Human description of company context for the year

3. statutory_surplus_annual
   id INTEGER PK
   year INTEGER REFERENCES fiscal_years(year)
   category_id INTEGER REFERENCES categories(id)
   amount REAL                    Surplus (million USD)
   source TEXT                    Traceability / footnote

4. statutory_surplus_quarterly   (pure distraction – Q1 … Q4 figures that sum to
   id INTEGER PK                  something *close* but *not identical* to the
   year INTEGER                   annual value, nudging the agent to prefer the
   quarter INTEGER                annual figures when asked about the “portion of
   category_id INTEGER            the total statutory surplus”.)
   amount REAL

5. adjustments                   Additional noise.  Not relevant for the final
   id INTEGER PK                  answer, but realistic in finance databases.
   year INTEGER
   category_id INTEGER
   adj_type TEXT                  e.g. "capital_return", "reserve_change"
   amount REAL
"""

###############################################################################
# Helper functions
###############################################################################

def chunk(iterable: List, size: int) -> List[Tuple]:
    """Split a flat list into equally-sized tuples for executemany."""
    return [tuple(iterable[i : i + size]) for i in range(0, len(iterable), size)]


def create_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            sector      TEXT,
            notes       TEXT
        );

        CREATE TABLE IF NOT EXISTS fiscal_years (
            year        INTEGER PRIMARY KEY,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS statutory_surplus_annual (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount      REAL NOT NULL,
            source      TEXT,
            FOREIGN KEY(year) REFERENCES fiscal_years(year),
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS statutory_surplus_quarterly (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            quarter     INTEGER CHECK (quarter BETWEEN 1 AND 4),
            category_id INTEGER NOT NULL,
            amount      REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES fiscal_years(year),
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS adjustments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            adj_type    TEXT NOT NULL,
            amount      REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES fiscal_years(year),
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );
        """
    )


def seed_reference_data(cur: sqlite3.Cursor):
    """Insert categories and fiscal_year rows."""
    categories = [
        ("property and casualty insurance subsidiaries", "Insurance", "P&C business"),
        ("u.s. life insurance subsidiaries", "Insurance", "Life business"),
        ("international operations", "Insurance", "Sold in 2014"),
        ("corporate & other", "Corporate", "Holding company results"),
        ("total", "Aggregate", "Sum of all categories")
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO categories (name, sector, notes) VALUES (?, ?, ?)",
        categories,
    )

    fiscal_year_rows = [
        (2012, "Baseline year before strategic shift"),
        (2013, "Pre-divestiture year"),
        (2014, "Year of Japanese business sale; captive closure"),
        (2015, "Post-sale stabilization year"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_years (year, description) VALUES (?, ?)",
        fiscal_year_rows,
    )


def get_category_id(cur: sqlite3.Cursor, name_keyword: str) -> int:
    cur.execute(
        "SELECT id FROM categories WHERE lower(name) LIKE '%' || lower(?) || '%'",
        (name_keyword,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category with keyword '{name_keyword}' not found.")
    return row[0]


def insert_annual_surplus(cur: sqlite3.Cursor):
    """Insert the annual statutory surplus figures (core + decoys)."""
    pnc_id = get_category_id(cur, "property and casualty")
    life_id = get_category_id(cur, "life insurance")
    total_id = get_category_id(cur, "total")
    intl_id = get_category_id(cur, "international")
    corp_id = get_category_id(cur, "corporate & other")

    rows = [
        # 2014 – critical numbers
        (2014, pnc_id,   8069,  "10-K Note 15"),
        (2014, life_id,  7157,  "10-K Note 15"),
        (2014, total_id, 15226, "10-K Consolidated"),
        # 2014 – distractions
        (2014, intl_id,  0,     "Sold 2014-06-30"),
        (2014, corp_id,  500,   "Holding company reserves"),

        # 2013
        (2013, pnc_id,   8022,  "10-K Note 15"),
        (2013, life_id,  6639,  "10-K Note 15"),
        (2013, total_id, 14661, "10-K Consolidated"),
        (2013, intl_id,  1200,  "Regulatory filing JP"),
        (2013, corp_id,  450,   "Holding company reserves"),

        # 2015 – mostly noise, purposely slightly inconsistent
        (2015, pnc_id,   7900,  "Management estimate"),
        (2015, life_id,  7200,  "Management estimate"),
        (2015, total_id, 15550, "Management estimate"),
        (2015, intl_id,  0,     "Divested"),
        (2015, corp_id,  600,   "Holding company reserves"),
    ]

    cur.executemany(
        """
        INSERT INTO statutory_surplus_annual (year, category_id, amount, source)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )


def insert_quarterly_surplus(cur: sqlite3.Cursor):
    """Populate quarterly figures (decoy data)."""
    # For each annual amount, distribute rough quarters with small random noise.
    cur.execute("SELECT year, category_id, amount FROM statutory_surplus_annual")
    annual_rows = cur.fetchall()
    q_rows = []
    for year, cat_id, annual_amt in annual_rows:
        remaining = annual_amt
        for q in range(1, 5):
            if q == 4:
                q_amount = remaining  # whatever is left
            else:
                # allocate a random 22-28% for Q1-Q3 and track remainder
                pct = random.uniform(0.22, 0.28)
                q_amount = round(annual_amt * pct, 2)
                remaining -= q_amount
            q_rows.append((year, q, cat_id, q_amount))
    cur.executemany(
        """
        INSERT INTO statutory_surplus_quarterly (year, quarter, category_id, amount)
        VALUES (?, ?, ?, ?)
        """,
        q_rows,
    )


def insert_adjustments(cur: sqlite3.Cursor):
    """Insert irrelevant but realistic adjustment entries to mislead greedy agents."""
    adj_types = ["capital_return", "reserve_change", "valuation_basis_change", "market_gain"]
    cur.execute("SELECT DISTINCT year, category_id FROM statutory_surplus_annual")
    targets = cur.fetchall()
    adj_rows = []
    for year, cat_id in targets:
        for _ in range(random.randint(1, 3)):
            amt = round(random.uniform(-500, 500), 2)
            adj_rows.append((year, cat_id, random.choice(adj_types), amt))
    cur.executemany(
        """
        INSERT INTO adjustments (year, category_id, adj_type, amount)
        VALUES (?, ?, ?, ?)
        """,
        adj_rows,
    )

###############################################################################
# Main entry point
###############################################################################

def build_augmented_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    seed_reference_data(cur)
    insert_annual_surplus(cur)
    insert_quarterly_surplus(cur)
    insert_adjustments(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create"
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_augmented_db(db_path)


if __name__ == "__main__":
    main()
