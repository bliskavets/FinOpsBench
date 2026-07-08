import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator
-------------------------------------
This generator greatly enriches the baseline `financial_metrics` table by
introducing a small, but realistic, financial-reporting data-model that splits
metrics across several relational tables.  Only a subset of the data is
relevant for the final answer, however many extra rows / tables are added to
increase the search space and make the environment more challenging.

SCHEMA OVERVIEW
===============
1.  metrics
    id INTEGER  PRIMARY KEY
    name TEXT UNIQUE NOT NULL            -- e.g. "operating cash flow"
    category TEXT                        -- e.g. "Cash-Flow Statement"

2.  annual_financials
    id INTEGER PRIMARY KEY
    metric_id INTEGER  NOT NULL          -- FK -> metrics.id
    year      INTEGER  NOT NULL
    value     REAL     NOT NULL          -- stored in millions USD

3.  quarterly_financials  (pure distraction for the agent)
    id INTEGER PRIMARY KEY
    metric_id  INTEGER  NOT NULL
    fiscal_year INTEGER NOT NULL
    quarter     INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4)
    value       REAL     NOT NULL

4.  companies (distraction – only one company is present)
    id INTEGER PRIMARY KEY,
    ticker TEXT UNIQUE NOT NULL,
    name   TEXT NOT NULL
"""

###############################################################################
# Helper data used to seed the DB
###############################################################################
METRICS = [
    # name,                   category
    ("operating cash flow",    "Cash-Flow Statement"),
    ("total debt",            "Balance Sheet"),
    ("net earnings",          "Income Statement"),
    ("capital expenditures",  "Cash-Flow Statement"),
    ("cash and cash equivalents", "Balance Sheet"),
    ("revenue",               "Income Statement"),
    ("total assets",          "Balance Sheet"),
    ("reserves",              "Other"),
]

# Truthful annual values required for the task
GROUND_TRUTH_ANNUALS = {
    ("operating cash flow", 2015): 4898.0,
    ("operating cash flow", 2016): 1500.0,
    ("operating cash flow", 2017): 2909.0,
    ("total debt",          2015): 13032.0,
    ("total debt",          2016): 10154.0,
    ("total debt",          2017): 10406.0,
}

# Extra irrelevant annual data (years & metrics) to enlarge search space
IRRELEVANT_YEARS = [2013, 2014, 2018, 2019]

def random_value():
    """Return a random float that looks like a plausible financial figure."""
    return round(random.uniform(200.0, 15000.0), 2)

###############################################################################
# DB creation logic
###############################################################################

def create_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop existing schema for idempotency
        cur.executescript(
            """
            DROP TABLE IF EXISTS quarterly_financials;
            DROP TABLE IF EXISTS annual_financials;
            DROP TABLE IF EXISTS metrics;
            DROP TABLE IF EXISTS companies;
            """
        )

        # Create tables
        cur.execute(
            """
            CREATE TABLE metrics (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                name      TEXT UNIQUE NOT NULL,
                category  TEXT
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE companies (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT UNIQUE NOT NULL,
                name   TEXT NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE annual_financials (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_id INTEGER  NOT NULL,
                year      INTEGER  NOT NULL,
                value     REAL     NOT NULL,
                FOREIGN KEY(metric_id) REFERENCES metrics(id)
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE quarterly_financials (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_id    INTEGER NOT NULL,
                fiscal_year  INTEGER NOT NULL,
                quarter      INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
                value        REAL    NOT NULL,
                FOREIGN KEY(metric_id) REFERENCES metrics(id)
            )
            """
        )

        # Seed single company
        cur.execute("INSERT INTO companies (ticker, name) VALUES (?, ?)", ("DVN", "Devon Energy Corporation"))

        # Insert metrics & keep map {name: id}
        metric_id_map = {}
        for name, cat in METRICS:
            cur.execute("INSERT INTO metrics (name, category) VALUES (?, ?)", (name, cat))
            metric_id_map[name] = cur.lastrowid

        # Populate annual_financials – include both critical and distracting rows
        # 1) Ground-truth values
        for (metric_name, year), val in GROUND_TRUTH_ANNUALS.items():
            cur.execute(
                "INSERT INTO annual_financials (metric_id, year, value) VALUES (?,?,?)",
                (metric_id_map[metric_name], year, val),
            )

        # 2) Irrelevant years & metrics
        random.seed(42)
        for metric_name in METRICS:
            mname = metric_name[0]
            for yr in IRRELEVANT_YEARS:
                cur.execute(
                    "INSERT INTO annual_financials (metric_id, year, value) VALUES (?,?,?)",
                    (metric_id_map[mname], yr, random_value()),
                )

        # 3) Populate quarterly_financials with purely random data (noise)
        for metric_name in METRICS:
            mname = metric_name[0]
            mid = metric_id_map[mname]
            for yr in range(2014, 2020):
                for q in range(1, 5):
                    cur.execute(
                        "INSERT INTO quarterly_financials (metric_id, fiscal_year, quarter, value) VALUES (?,?,?,?)",
                        (mid, yr, q, random_value()),
                    )

        conn.commit()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path for the sqlite DB file.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
