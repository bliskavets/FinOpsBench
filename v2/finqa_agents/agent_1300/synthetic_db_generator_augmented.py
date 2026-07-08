import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator
-------------------------------------
This generator builds a *richer* SQLite database than the baseline version.
Several additional tables, rows and relationships are introduced in order to
make the retrieval path towards the final answer longer / more complex.

Schema
------
1. segments
   id                INTEGER  PK
   name              TEXT     UNIQUE
   category          TEXT
   established_year  INTEGER
   discontinued_year INTEGER   -- NULL if still active

2. regional_segment_sales
   id            INTEGER  PK
   segment_id    INTEGER  FK → segments(id)
   fiscal_year   INTEGER
   region        TEXT                 -- e.g. "Americas", "EMEA", "APAC"
   net_sales_mn  INTEGER              -- value in millions USD

   (The net-sales figure for a segment/year can be reconstructed by summing
    across regions.)

3. company_financials
   id          INTEGER PK
   fiscal_year INTEGER
   metric      TEXT                 -- e.g. "net_sales", "gross_profit" …
   amount_mn   INTEGER              -- value in millions USD

Only a *subset* of rows is actually required to answer the target question,
but a generous amount of decoy data is inserted to increase complexity.
"""


# ---------------------------------------------------------------------------
# Data definitions
# ---------------------------------------------------------------------------
SEGMENTS: List[Tuple[str, str, int, int]] = [
    ("Consumer Foods", "Core", 1990, None),
    ("Food and Ingredients", "Core", 1990, None),
    ("Trading and Merchandising", "Core", 1995, None),
    ("International Foods", "Core", 1992, None),
    # Distractor / non-relevant segments
    ("Pet Foods", "Non-core", 2001, 2004),  # discontinued before 2005
    ("Logistics Services", "Support", 1998, None),
]

# Regional sales figures (in millions USD)
# Tuple layout: (segment_name, fiscal_year, region, net_sales_mn)
REGIONAL_SALES: List[Tuple[str, int, str, int]] = [
    # ---------- Fiscal 2005 (critical data) ----------
    # Values chosen so that they sum up *exactly* to the numbers from the
    # original disclosure (table in prompt).
    ("Consumer Foods", 2005, "Americas", 3500),
    ("Consumer Foods", 2005, "EMEA",      2000),
    ("Consumer Foods", 2005, "APAC",      1098),

    ("Food and Ingredients", 2005, "Americas", 1500),
    ("Food and Ingredients", 2005, "EMEA",       900),
    ("Food and Ingredients", 2005, "APAC",       586),  # 1500+900+586 = 2986

    ("Trading and Merchandising", 2005, "Americas", 600),
    ("Trading and Merchandising", 2005, "EMEA",      400),
    ("Trading and Merchandising", 2005, "APAC",      224),  # 600+400+224 = 1224

    ("International Foods", 2005, "Americas", 150),
    ("International Foods", 2005, "EMEA",      176),
    ("International Foods", 2005, "APAC",      250),  # 150+176+250 = 576

    # ---------- Fiscal 2004 (decoy) ----------
    ("Consumer Foods", 2004, "Americas", 3600),
    ("Consumer Foods", 2004, "EMEA",      1900),
    ("Consumer Foods", 2004, "APAC",      1000),
    ("Food and Ingredients", 2004, "Americas", 1400),
    ("Food and Ingredients", 2004, "EMEA",       800),
    ("Food and Ingredients", 2004, "APAC",       500),

    # Distractor segment Pet Foods (exists only in 2004)
    ("Pet Foods", 2004, "Americas", 200),
    ("Pet Foods", 2004, "EMEA",       150),
    ("Pet Foods", 2004, "APAC",       100),

    # ---------- Fiscal 2006 (decoy) ----------
    ("Consumer Foods", 2006, "Americas", 3400),
    ("Consumer Foods", 2006, "EMEA",      2100),
    ("Consumer Foods", 2006, "APAC",      1004),
    ("Food and Ingredients", 2006, "Americas", 1600),
    ("Food and Ingredients", 2006, "EMEA",       950),
    ("Food and Ingredients", 2006, "APAC",       700),

    # Logistics Services (support segment) – irrelevant but noisy
    ("Logistics Services", 2006, "Americas", 400),
    ("Logistics Services", 2006, "EMEA",       250),
    ("Logistics Services", 2006, "APAC",       150),
]

# Company-wide totals we care about
COMPANY_TOTALS: List[Tuple[int, str, int]] = [
    (2004, "net_sales", 11250),  # decoy
    (2005, "net_sales", 11384),  # TRUE value required for answer
    (2006, "net_sales", 11482),  # decoy
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    """Create all necessary tables in the SQLite database."""
    cur.executescript(
        """
        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT,
            established_year INTEGER,
            discontinued_year INTEGER
        );

        CREATE TABLE regional_segment_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            region TEXT NOT NULL,
            net_sales_mn INTEGER NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );

        CREATE TABLE company_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount_mn INTEGER NOT NULL
        );
        """
    )


def populate_segments(cur: sqlite3.Cursor):
    """Insert rows into the `segments` table and return a name → id map."""
    name_to_id = {}
    for name, category, est_year, disc_year in SEGMENTS:
        cur.execute(
            "INSERT INTO segments (name, category, established_year, discontinued_year) VALUES (?,?,?,?);",
            (name, category, est_year, disc_year),
        )
        name_to_id[name] = cur.lastrowid
    return name_to_id


def populate_regional_sales(cur: sqlite3.Cursor, name_to_id):
    for seg_name, fiscal_year, region, amount in REGIONAL_SALES:
        seg_id = name_to_id[seg_name]
        cur.execute(
            """
            INSERT INTO regional_segment_sales (segment_id, fiscal_year, region, net_sales_mn)
            VALUES (?,?,?,?);
            """,
            (seg_id, fiscal_year, region, amount),
        )


def populate_company_totals(cur: sqlite3.Cursor):
    for fiscal_year, metric, amount_mn in COMPANY_TOTALS:
        cur.execute(
            "INSERT INTO company_financials (fiscal_year, metric, amount_mn) VALUES (?,?,?);",
            (fiscal_year, metric, amount_mn),
        )


# ---------------------------------------------------------------------------
# Builder entry point
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. schema
    create_schema(cur)

    # 2. contents
    name_to_id = populate_segments(cur)
    populate_regional_sales(cur, name_to_id)
    populate_company_totals(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
