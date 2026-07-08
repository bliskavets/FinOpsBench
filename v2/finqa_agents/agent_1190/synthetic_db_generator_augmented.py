import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented Synthetic Finance DB Generator
----------------------------------------
This script creates a richer, more realistic SQLite database than the minimal
version.  It introduces multiple entities (companies, fiscal years, financial
metrics) and stores metric values in a fact table.  Only a *subset* of the data
is relevant to the target QA task (growth in net-revenue for Entergy
Mississippi, Inc. between 2007 and 2008) but many additional, distracting rows
are inserted to make the environment more challenging for an agent.

Schema (star-like):
  • company(id PK, name TEXT UNIQUE)
  • fiscal_year(id PK, year INTEGER UNIQUE)
  • metric(id PK, name TEXT UNIQUE)
  • metric_value(company_id FK→company, year_id FK→fiscal_year,
                 metric_id FK→metric, amount_millions REAL,
                 PRIMARY KEY(company_id, year_id, metric_id))

Key facts preserved:
  Entergy Mississippi, Inc.
    – 2007 net revenue = 486.9 (millions USD)
    – 2008 net revenue = 498.8 (millions USD)

All other rows are synthetic noise.
"""


TARGET_COMPANY = "Entergy Mississippi, Inc."
TARGET_METRIC = "net_revenue"

# The critical data points needed to ultimately answer the question.
CRITICAL_VALUES = {
    2007: 486.9,
    2008: 498.8,
}

# Additional synthetic configuration ----------------------------------------------------
OTHER_COMPANIES = [
    "Alpha Energy Corp.",
    "Delta Utilities LLC",
    "Sunrise Power Holdings",
    "Riverbend Electric Co.",
]
OTHER_METRICS = [
    "operating_income",
    "ebitda",
    "free_cash_flow",
    "capital_expenditures",
]
YEARS = list(range(2005, 2011))  # 2005-2010 inclusive


def build_database(db_path: Path):
    # ---------------------------------------------------------------------
    # Initialise / reset DB
    # ---------------------------------------------------------------------
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # wipe for idempotency
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE company (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT NOT NULL UNIQUE
        );

        CREATE TABLE fiscal_year (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE metric (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT NOT NULL UNIQUE
        );

        CREATE TABLE metric_value (
            company_id INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (company_id, year_id, metric_id),
            FOREIGN KEY (company_id) REFERENCES company(id),
            FOREIGN KEY (year_id)    REFERENCES fiscal_year(id),
            FOREIGN KEY (metric_id)  REFERENCES metric(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate dimension tables
    # ---------------------------------------------------------------------
    # Companies
    companies = OTHER_COMPANIES + [TARGET_COMPANY]
    cur.executemany("INSERT INTO company(name) VALUES (?)", [(c,) for c in companies])

    # Fiscal years
    cur.executemany("INSERT INTO fiscal_year(year) VALUES (?)", [(y,) for y in YEARS])

    # Metrics
    metrics = OTHER_METRICS + [TARGET_METRIC]
    cur.executemany("INSERT INTO metric(name) VALUES (?)", [(m,) for m in metrics])

    # Helper maps (name ➜ id) for fast inserts
    cur.execute("SELECT id, name FROM company")
    company_id_of = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT id, year FROM fiscal_year")
    year_id_of = {year: yid for yid, year in cur.fetchall()}

    cur.execute("SELECT id, name FROM metric")
    metric_id_of = {name: mid for mid, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Insert metric values
    # ---------------------------------------------------------------------
    random.seed(42)  # deterministic noise
    rows = []

    # 1) Critical rows (needed for answer)
    for yr, amt in CRITICAL_VALUES.items():
        rows.append(
            (
                company_id_of[TARGET_COMPANY],
                year_id_of[yr],
                metric_id_of[TARGET_METRIC],
                amt,
            )
        )

    # 2) Distractor rows — same metric for other companies & years
    for company in OTHER_COMPANIES:
        for yr in YEARS:
            value = round(random.uniform(300, 800), 1)
            rows.append(
                (
                    company_id_of[company],
                    year_id_of[yr],
                    metric_id_of[TARGET_METRIC],
                    value,
                )
            )

    # 3) Distractor rows — other metrics for all companies & years including target
    for metric in OTHER_METRICS:
        for company in companies:  # include Entergy Mississippi
            for yr in YEARS:
                value = round(random.uniform(100, 600), 1)
                rows.append(
                    (
                        company_id_of[company],
                        year_id_of[yr],
                        metric_id_of[metric],
                        value,
                    )
                )

    # Bulk insert
    cur.executemany(
        "INSERT INTO metric_value(company_id, year_id, metric_id, amount_millions) "
        "VALUES (?, ?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
