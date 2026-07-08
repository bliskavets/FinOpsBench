import argparse
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
A *richer* synthetic finance database intended to make the reasoning path
longer (and therefore harder) for an agentic model.  The schema introduces
several dimensions plus noisy, irrelevant data so that the correct answer is
still derivable but hidden among distractors.

Schema Overview
===============
1. companies
   id   INTEGER PRIMARY KEY
   name TEXT    UNIQUE NOT NULL

2. metrics
   id   INTEGER PRIMARY KEY
   name TEXT    UNIQUE NOT NULL      -- e.g. 'revenue', 'operating_income'

3. fiscal_years
   id   INTEGER PRIMARY KEY
   year INTEGER UNIQUE NOT NULL      -- e.g. 2014

4. income_statement  ( *fact* table )
   company_id INTEGER  REFERENCES companies(id)
   metric_id  INTEGER  REFERENCES metrics(id)
   year_id    INTEGER  REFERENCES fiscal_years(id)
   amount     REAL     NOT NULL                -- stored in millions USD
   PRIMARY KEY (company_id, metric_id, year_id)

The *only* tuples that matter for the target question are the revenue amounts
for the flagship company ("Acme Corp") in 2013 and 2014.  All other rows are
pure noise designed to distract.  Each noise row is generated with random but
plausible values so that SQL-level filtering is mandatory.
"""

FLAGSHIP_COMPANY = "Acme Corp"
FLAGSHIP_REVENUES = {
    2013: 7789.0,
    2014: 7834.0,
}

# A handful of extra companies with meaningless data (distractors)
DISTRACTOR_COMPANIES = [
    "Globex International",
    "Soylent Industries",
    "Initech LLC",
    "Umbrella Holdings",
]

# Metrics we want in the DB (only some are relevant)
METRICS: List[Tuple[str, Tuple[int, int]]] = [
    ("revenue", (5000, 10000)),            # range for random distractor data
    ("operating_income", (500, 2000)),
    ("gross_profit", (2000, 8000)),
    ("eps", (1, 10)),
]

YEARS = list(range(2010, 2017))

###############################################################################
# Helper functions
###############################################################################

def rnd_amount(low: int, high: int) -> float:
    """Return a random float with 1-decimal precision in given range."""
    return round(random.uniform(low, high), 1)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS fiscal_years (
            id   INTEGER PRIMARY KEY,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS income_statement (
            company_id INTEGER NOT NULL REFERENCES companies(id),
            metric_id  INTEGER NOT NULL REFERENCES metrics(id),
            year_id    INTEGER NOT NULL REFERENCES fiscal_years(id),
            amount     REAL    NOT NULL,
            PRIMARY KEY (company_id, metric_id, year_id)
        );
        """
    )
    conn.commit()


def seed_dimension_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Companies
    companies = [FLAGSHIP_COMPANY] + DISTRACTOR_COMPANIES
    cur.executemany("INSERT OR IGNORE INTO companies(name) VALUES (?)", [(c,) for c in companies])

    # Metrics
    cur.executemany("INSERT OR IGNORE INTO metrics(name) VALUES (?)", [(m[0],) for m in METRICS])

    # Fiscal years
    cur.executemany("INSERT OR IGNORE INTO fiscal_years(year) VALUES (?)", [(y,) for y in YEARS])

    conn.commit()


def get_id(conn: sqlite3.Connection, table: str, column: str, value):
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    return row[0]


def populate_fact_table(conn: sqlite3.Connection):
    cur = conn.cursor()

    # IDs for quick reference
    flagship_id = get_id(conn, "companies", "name", FLAGSHIP_COMPANY)

    metric_ids = {name: get_id(conn, "metrics", "name", name) for name, _ in METRICS}
    year_ids = {year: get_id(conn, "fiscal_years", "year", year) for year in YEARS}

    # Insert flagship revenues for 2013 & 2014 (ground truth)
    metric_revenue_id = metric_ids["revenue"]
    for yr, amt in FLAGSHIP_REVENUES.items():
        cur.execute(
            "INSERT OR REPLACE INTO income_statement VALUES (?, ?, ?, ?)",
            (flagship_id, metric_revenue_id, year_ids[yr], amt),
        )

    # Insert *irrelevant* data for other combinations ----------------------------------
    for company in DISTRACTOR_COMPANIES + [FLAGSHIP_COMPANY]:
        company_id = get_id(conn, "companies", "name", company)
        for metric_name, (lo, hi) in METRICS:
            metric_id = metric_ids[metric_name]
            for yr in YEARS:
                # Skip the two ground-truth rows we already inserted
                if company == FLAGSHIP_COMPANY and metric_name == "revenue" and yr in FLAGSHIP_REVENUES:
                    continue

                # Generate random but plausible values
                amount = rnd_amount(lo, hi)
                cur.execute(
                    "INSERT OR REPLACE INTO income_statement VALUES (?, ?, ?, ?)",
                    (company_id, metric_id, year_ids[yr], amount),
                )

    conn.commit()

###############################################################################
# main
###############################################################################

def main(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        seed_dimension_tables(conn)
        populate_fact_table(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite DB.",
    )
    args = parser.parse_args()
    main(args.output)
