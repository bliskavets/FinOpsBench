import argparse
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This **augmented** version of the database generator makes the schema noticeably
richer than the minimal one created in step-2.  It introduces noise (irrelevant
companies, extra financial metrics, additional years, etc.) so that an agent
has to reason through multiple hops and ignore distractors while still being
able to obtain the correct answer.

Schema
======
companies
    company_id  INTEGER  PRIMARY KEY
    name        TEXT     UNIQUE NOT NULL

financial_metrics
    metric_id   INTEGER  PRIMARY KEY
    metric_name TEXT     UNIQUE NOT NULL   -- e.g. "net revenue", "opex"

yearly_financials
    id          INTEGER  PRIMARY KEY
    company_id  INTEGER  NOT NULL  REFERENCES companies(company_id)
    metric_id   INTEGER  NOT NULL  REFERENCES financial_metrics(metric_id)
    year        INTEGER  NOT NULL
    amount      REAL     NOT NULL          -- stored in millions of USD

The question can be answered with two specific rows in `yearly_financials`
that correspond to "Entergy Arkansas Inc.", metric "net revenue", and years
2003 & 2004.  All other rows are purely distractors.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

TARGET_COMPANY = "Entergy Arkansas Inc."
TARGET_METRIC = "net revenue"
TARGET_DATA: List[Tuple[int, float]] = [
    (2003, 998.7),
    (2004, 978.4),  #  → difference = -20.3 (which is the expected answer)
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS yearly_financials;
        DROP TABLE IF EXISTS financial_metrics;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financial_metrics (
            metric_id   INTEGER PRIMARY KEY,
            metric_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE yearly_financials (
            id         INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL REFERENCES companies(company_id),
            metric_id  INTEGER NOT NULL REFERENCES financial_metrics(metric_id),
            year       INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            UNIQUE(company_id, metric_id, year)
        );
        """
    )


def _insert_companies(cur: sqlite3.Cursor) -> int:
    """Insert the target company plus a handful of irrelevant ones. Return its id."""
    companies = [
        TARGET_COMPANY,
        "Acme Energy Corp.",
        "Magnolia Utilities LLC",
        "Pine State Power & Light",
        "Bluegrass Transmission Co.",
        "Gulf Coast Electric",
    ]
    cur.executemany("INSERT INTO companies (name) VALUES (?);", [(c,) for c in companies])

    cur.execute("SELECT company_id FROM companies WHERE name = ?;", (TARGET_COMPANY,))
    return cur.fetchone()[0]


def _insert_metrics(cur: sqlite3.Cursor) -> int:
    """Insert the target metric plus distractor metrics. Return ID of target metric."""
    metrics = [
        TARGET_METRIC,
        "operating expenses",
        "gross margin",
        "EBITDA",
        "capital expenditures",
    ]
    cur.executemany("INSERT INTO financial_metrics (metric_name) VALUES (?);", [(m,) for m in metrics])

    cur.execute(
        "SELECT metric_id FROM financial_metrics WHERE metric_name = ?;", (TARGET_METRIC,)
    )
    return cur.fetchone()[0]


def _insert_yearly_financials(cur: sqlite3.Cursor, company_id: int, metric_id: int) -> None:
    """Insert rows for both the target data AND many irrelevant ones."""
    # Insert the two rows that actually matter.
    cur.executemany(
        "INSERT INTO yearly_financials (company_id, metric_id, year, amount) VALUES (?,?,?,?);",
        [(company_id, metric_id, year, amount) for year, amount in TARGET_DATA],
    )

    # Insert distractor rows: same company but other metrics / years
    distractor_years = list(range(2000, 2008))
    distractor_metrics = [
        "operating expenses",
        "gross margin",
        "EBITDA",
        "capital expenditures",
    ]

    # Retrieve metric IDs for the distractor metrics.
    cur.execute("SELECT metric_id, metric_name FROM financial_metrics;")
    metric_lookup = {name: mid for mid, name in cur.fetchall()}

    for year in distractor_years:
        for m in distractor_metrics:
            amount = round(random.uniform(50.0, 1500.0), 1)
            cur.execute(
                "INSERT INTO yearly_financials (company_id, metric_id, year, amount) VALUES (?,?,?,?);",
                (company_id, metric_lookup[m], year, amount),
            )

    # Insert rows for other companies & other metrics (large noisy dataset)
    cur.execute("SELECT company_id, name FROM companies WHERE name != ?;", (TARGET_COMPANY,))
    other_company_ids = [row[0] for row in cur.fetchall()]

    years_pool = list(range(1999, 2007))
    for cid in other_company_ids:
        for metric_id_row in metric_lookup.values():
            for yr in years_pool:
                # Randomly skip some insertions to make a sparse-ish table
                if random.random() < 0.3:
                    continue
                amount = round(random.uniform(10.0, 2000.0), 1)
                cur.execute(
                    "INSERT OR IGNORE INTO yearly_financials (company_id, metric_id, year, amount) VALUES (?,?,?,?);",
                    (cid, metric_id_row, yr, amount),
                )


def generate_database(path: str = DB_DEFAULT_PATH):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)
    target_company_id = _insert_companies(cur)
    target_metric_id = _insert_metrics(cur)
    _insert_yearly_financials(cur, target_company_id, target_metric_id)

    conn.commit()
    conn.close()


# ------------------------------ main() CLI -------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Output SQLite file path")
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()