import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This augmented database generator builds a **richer** synthetic SQLite database
that models multiple companies, many cash-flow metrics and several fiscal years.
The schema purposely splits concepts across three interconnected tables so that
answering the sample question will require (at minimum) a two-hop reasoning
path:
    1. Resolve the company & metric identifiers.
    2. Use those identifiers – together with year – to fetch the amount.
Unrelated rows / metrics / companies are inserted as *distractors* to increase
reasoning complexity for agentic models.

Schema
======
companies(
    company_id INTEGER PRIMARY KEY,
    name TEXT UNIQUE
);

metrics(
    metric_id  INTEGER PRIMARY KEY,
    name       TEXT UNIQUE,
    category   TEXT
);

cash_flow(
    company_id INTEGER,
    year       INTEGER,
    metric_id  INTEGER,
    amount     INTEGER,          -- stored in millions (same units as scenario)
    PRIMARY KEY (company_id, year, metric_id),
    FOREIGN KEY(company_id) REFERENCES companies(company_id),
    FOREIGN KEY(metric_id)  REFERENCES metrics(metric_id)
);

The *only* rows strictly necessary to answer the question are the two amounts
for Intel’s “net cash provided by operating activities” for 2012 & 2013.
However, many other rows are inserted (additional companies, metrics, years)
to form realistic noise.
"""

def create_tables(cur: sqlite3.Cursor) -> None:
    cur.execute(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            category TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cash_flow (
            company_id INTEGER,
            year INTEGER,
            metric_id INTEGER,
            amount INTEGER,
            PRIMARY KEY (company_id, year, metric_id),
            FOREIGN KEY(company_id) REFERENCES companies(company_id),
            FOREIGN KEY(metric_id)  REFERENCES metrics(metric_id)
        );
        """
    )


def seed_companies(cur: sqlite3.Cursor) -> None:
    companies: List[str] = [
        "Intel",          # the company from the scenario
        "AMD",            # distractor
        "Apple"           # distractor
    ]
    cur.executemany(
        "INSERT INTO companies(name) VALUES (?);",
        [(c,) for c in companies]
    )


def seed_metrics(cur: sqlite3.Cursor) -> None:
    metrics: List[Tuple[str, str]] = [
        ("net cash provided by operating activities", "Operating Activities"),
        ("net cash used for investing activities",   "Investing Activities"),
        ("net cash used for financing activities",   "Financing Activities"),
        ("effect of exchange rate fluctuations on cash and cash equivalents", "Other"),
        ("net increase (decrease) in cash and cash equivalents", "Summary")
    ]
    cur.executemany(
        "INSERT INTO metrics(name, category) VALUES (?, ?);",
        metrics
    )


def seed_cash_flow(cur: sqlite3.Cursor) -> None:
    # Helper look-ups to map names → ids
    cur.execute("SELECT company_id, name FROM companies;")
    company_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT metric_id, name FROM metrics;")
    metric_map = {name: mid for mid, name in cur.fetchall()}

    rows = []

    # Intel (relevant + extra years)
    intel = company_map["Intel"]
    m_oper = metric_map["net cash provided by operating activities"]
    rows += [
        (intel, 2011, m_oper, 20963),    # noise but plausible from scenario
        (intel, 2012, m_oper, 18884),    # REQUIRED (old value)
        (intel, 2013, m_oper, 20776),    # REQUIRED (new value)
        (intel, 2014, m_oper, 21500),    # extra noise year
    ]

    # Add other metrics for same years (distractors)
    m_invest = metric_map["net cash used for investing activities"]
    rows += [
        (intel, 2012, m_invest, -14060),
        (intel, 2013, m_invest, -18073),
    ]

    # Additional companies – AMD & Apple – with overlapping metrics/years
    amd  = company_map["AMD"]
    appl = company_map["Apple"]

    other_rows = [
        (amd,  2012, m_oper,  500),
        (amd,  2013, m_oper,  750),
        (appl, 2012, m_oper,  41863),
        (appl, 2013, m_oper,  53631),
    ]
    rows.extend(other_rows)

    cur.executemany(
        "INSERT INTO cash_flow(company_id, year, metric_id, amount) VALUES (?,?,?,?);",
        rows
    )


def create_db(path: str) -> None:
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_tables(cur)
    seed_companies(cur)
    seed_metrics(cur)
    seed_cash_flow(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Create an augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to output SQLite database file"
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
