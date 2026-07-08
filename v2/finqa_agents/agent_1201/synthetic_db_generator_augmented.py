import argparse
import random
import sqlite3
from datetime import datetime

"""
This augmented DB generator builds on the minimal database but introduces:
1. A proper relational structure (companies, filings, metrics).
2. Multiple companies and multiple years of data – most of which are distractors.
3. Storage of monetary amounts in raw US dollars rather than in millions – the
   agent will need to convert them through a helper tool.
The **true** data that are required to answer the question are still present
(and unchanged numerically), but they now hide in a deeper structure.
"""

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    cur.execute("DROP TABLE IF EXISTS metrics")
    cur.execute("DROP TABLE IF EXISTS rate_filings")
    cur.execute("DROP TABLE IF EXISTS companies")

    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE rate_filings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            filing_year INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filing_id INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            amount_dollars REAL NOT NULL,
            FOREIGN KEY (filing_id) REFERENCES rate_filings(id)
        )
        """
    )

    con.commit()


def _insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT INTO companies (name) VALUES (?)", (name,))
    return cur.lastrowid


def _insert_filing(cur: sqlite3.Cursor, company_id: int, filing_year: int) -> int:
    cur.execute(
        "INSERT INTO rate_filings (company_id, filing_year, created_at) VALUES (?, ?, ?)",
        (company_id, filing_year, datetime.utcnow().isoformat()),
    )
    return cur.lastrowid


def _insert_metric(cur: sqlite3.Cursor, filing_id: int, name: str, amount: float):
    cur.execute(
        "INSERT INTO metrics (filing_id, metric_name, amount_dollars) VALUES (?, ?, ?)",
        (filing_id, name, amount),
    )


def populate_true_data(con: sqlite3.Connection):
    """Insert the *real* data required for the answer (Entergy Arkansas 2016)."""
    cur = con.cursor()
    company_id = _insert_company(cur, "Entergy Arkansas")
    filing_id = _insert_filing(cur, company_id, 2016)

    # Values expressed in raw dollars (i.e., 268.4 million == 268_400_000)
    _insert_metric(cur, filing_id, "requested_retail_rate_increase", 268_400_000)
    _insert_metric(cur, filing_id, "net_revenue_increase", 167_000_000)
    _insert_metric(cur, filing_id, "authorized_roce", 0.0975)  # distractor
    con.commit()


def populate_distractor_data(con: sqlite3.Connection):
    """Add many irrelevant companies, filings, and metrics to mislead naive agents."""
    cur = con.cursor()

    dummy_companies = [
        "Entergy Louisiana",
        "Entergy Mississippi",
        "Random Power Co",
        "Utility Solutions Inc",
        "Green Energy Corp",
    ]
    metric_names = [
        "requested_retail_rate_increase",
        "net_revenue_increase",
        "operating_margin",
        "customer_growth",
        "capital_expenditures",
    ]

    for comp in dummy_companies:
        comp_id = _insert_company(cur, comp)
        for year in range(2014, 2020):
            filing_id = _insert_filing(cur, comp_id, year)
            for m in metric_names:
                # Random but plausible ranges (in dollars where applicable)
                if "increase" in m:
                    amount = random.uniform(50, 400) * 1_000_000  # dollars
                elif m == "operating_margin":
                    amount = random.uniform(0.05, 0.20)
                elif m == "customer_growth":
                    amount = random.uniform(-0.02, 0.05)
                else:  # capex
                    amount = random.uniform(20, 600) * 1_000_000
                _insert_metric(cur, filing_id, m, amount)
    con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Destination SQLite DB path"
    )
    args = parser.parse_args()

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_true_data(con)
        populate_distractor_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()