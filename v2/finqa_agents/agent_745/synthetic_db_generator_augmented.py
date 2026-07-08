import argparse
import sqlite3
import os
from typing import List, Tuple

"""
Augmented synthetic database generator
--------------------------------------
Compared with the minimal version, this script builds a noticeably richer
schema and fills it with many additional rows that are **not** required to
answer the target question.  The purpose is to lengthen the reasoning path
and add potential distractions for an autonomous agent.

Schema definition
=================
1. revenue_categories
   - category_id   INTEGER PRIMARY KEY
   - name          TEXT UNIQUE NOT NULL
   - sector        TEXT                 -- high-level grouping (e.g. "trading")

2. yearly_revenues
   - rev_id        INTEGER PRIMARY KEY AUTOINCREMENT
   - category_id   INTEGER NOT NULL              (FK → revenue_categories)
   - fiscal_year   INTEGER NOT NULL
   - amount_million REAL   NOT NULL              -- revenue expressed in $MM
   - currency      TEXT DEFAULT 'USD'            -- keep simple, always USD here

3. quarterly_revenues        (NOT required for the answer)
   - q_id          INTEGER PRIMARY KEY AUTOINCREMENT
   - rev_id        INTEGER NOT NULL              (FK → yearly_revenues)
   - quarter       TEXT CHECK(quarter IN ('Q1','Q2','Q3','Q4'))
   - amount_million REAL NOT NULL

4. meta_financials            (completely irrelevant for the task)
   - year          INTEGER
   - metric        TEXT
   - value         REAL

The agent only really needs rows in yearly_revenues for the category
"foreign exchange" in the years 2012 & 2013, but we add many additional rows
and tables to create noise.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

CATEGORY_DATA: List[Tuple[str, str]] = [
    ("net interest income", "interest"),
    ("noninterest income", "income"),
    ("total customer-related trading revenue", "trading"),
    ("securities underwriting and trading", "trading"),
    ("foreign exchange", "trading"),
    ("financial derivatives and other", "trading"),
    ("proprietary trading", "trading"),
]

# Known revenue figures that matter for the task
FOREIGN_EXCHANGE_YEARLY = {
    2011: 85.0,
    2012: 92.0,
    2013: 94.0,
    2014: 90.0,
    2015: 97.0,
}

# Template values for other categories (pure noise)
DUMMY_YEARS = list(range(2010, 2016))

def build_db(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old objects if they exist so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS quarterly_revenues")
    cur.execute("DROP TABLE IF EXISTS yearly_revenues")
    cur.execute("DROP TABLE IF EXISTS revenue_categories")
    cur.execute("DROP TABLE IF EXISTS meta_financials")

    # Create tables
    cur.execute(
        """
        CREATE TABLE revenue_categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL,
            sector        TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_revenues (
            rev_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            currency      TEXT DEFAULT 'USD',
            FOREIGN KEY (category_id) REFERENCES revenue_categories (category_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE quarterly_revenues (
            q_id          INTEGER PRIMARY KEY AUTOINCREMENT,
            rev_id        INTEGER NOT NULL,
            quarter       TEXT CHECK(quarter IN ('Q1','Q2','Q3','Q4')),
            amount_million REAL NOT NULL,
            FOREIGN KEY (rev_id) REFERENCES yearly_revenues (rev_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE meta_financials (
            year   INTEGER,
            metric TEXT,
            value  REAL
        )
        """
    )

    # ---------------------------------------------------------------------
    # Populate revenue_categories
    # ---------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO revenue_categories (name, sector) VALUES (?, ?)", CATEGORY_DATA
    )

    # Helper to look up category_id quickly
    cur.execute("SELECT category_id, name FROM revenue_categories")
    cat_lookup = {name: cid for cid, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Populate yearly_revenues
    # ---------------------------------------------------------------------
    yearly_rows: List[Tuple[int, int, float]] = []  # (category_id, fiscal_year, amount)

    # 1. Correct rows for foreign exchange (needed for the task)
    fx_cat_id = cat_lookup["foreign exchange"]
    for yr, amt in FOREIGN_EXCHANGE_YEARLY.items():
        yearly_rows.append((fx_cat_id, yr, amt))

    # 2. Noise rows for all other categories across many years
    import random
    random.seed(42)  # keep deterministic

    for cat, _sector in CATEGORY_DATA:
        if cat == "foreign exchange":
            continue  # already handled
        cid = cat_lookup[cat]
        for y in DUMMY_YEARS:
            # Generate some semi-plausible but irrelevant numbers
            base = random.uniform(50, 200)
            yearly_rows.append((cid, y, round(base + (y - 2010) * random.uniform(-2, 3), 1)))

    cur.executemany(
        "INSERT INTO yearly_revenues (category_id, fiscal_year, amount_million) VALUES (?,?,?)",
        yearly_rows,
    )

    # ---------------------------------------------------------------------
    # Populate quarterly_revenues for *some* rows (pure distraction)
    # ---------------------------------------------------------------------
    cur.execute("SELECT rev_id, amount_million FROM yearly_revenues")
    year_rows = cur.fetchall()
    quarterly_rows = []
    for rev_id, amount in year_rows:
        # Split the yearly amount into 4 quarters with some noise that sums back
        base_q = amount / 4.0
        q_values = [round(base_q * random.uniform(0.9, 1.1), 2) for _ in range(3)]
        q_sum = sum(q_values)
        q_values.append(round(amount - q_sum, 2))  # ensure exact total
        for idx, q in enumerate(["Q1", "Q2", "Q3", "Q4"]):
            quarterly_rows.append((rev_id, q, q_values[idx]))

    cur.executemany(
        "INSERT INTO quarterly_revenues (rev_id, quarter, amount_million) VALUES (?,?,?)",
        quarterly_rows,
    )

    # ---------------------------------------------------------------------
    # Populate totally irrelevant meta_financials
    # ---------------------------------------------------------------------
    meta_rows = []
    for year in range(2010, 2016):
        meta_rows.append((year, "GDP_GROWTH", random.uniform(1.5, 3.5)))
        meta_rows.append((year, "INFLATION", random.uniform(1.0, 2.5)))
    cur.executemany("INSERT INTO meta_financials (year, metric, value) VALUES (?,?,?)", meta_rows)

    # Finalise
    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database for finance tasks."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()
    build_db(args.output)

if __name__ == "__main__":
    main()
