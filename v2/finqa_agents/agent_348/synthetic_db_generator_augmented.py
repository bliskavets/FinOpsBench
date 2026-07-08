import argparse
import random
import sqlite3
from typing import List, Tuple

"""
This *augmented* DB generator normalises the simple single-table schema used in the
basic environment into a multi-table relational design and populates it with
considerably more (mostly irrelevant) data so that an agent needs to perform
several hops – at minimum two joins – to reach the figures that matter for the
question (net revenue 2010 vs 2011).

Tables
------
1. financial_statements
   statement_id  INTEGER  PK
   year          INTEGER  e.g. 2011
   statement_type TEXT    e.g. "income", "balance", "cash_flow"

2. metrics
   metric_id  INTEGER  PK
   name       TEXT UNIQUE  e.g. "net_revenue"
   description TEXT

3. statement_metrics   (junction table)
   statement_id  INTEGER  FK→financial_statements.statement_id
   metric_id     INTEGER  FK→metrics.metric_id
   amount        REAL     value in millions USD
   unit          TEXT     e.g. "million_usd"
   PRIMARY KEY (statement_id, metric_id)

The numbers required to answer the question are stored only in *statement_metrics*.
All other rows and even other metrics for the same years are noise to increase
reasoning difficulty.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# Years we will create statements for (lots of noise years around the target)
YEARS = list(range(2008, 2016))  # 2008 … 2015 inclusive

# Metric definitions (first entry must be net_revenue for convenience later)
METRICS: List[Tuple[str, str]] = [
    ("net_revenue", "Net revenue (operating revenues net of fuel and purchased power)"),
    ("gross_revenue", "Total revenue before deductions"),
    ("operating_income", "Operating income"),
    ("interest_expense", "Interest expense"),
]

# Target values needed for the question
TARGET_NET_REVENUE = {
    2010: 1043.7,
    2011: 886.2,
}


def create_augmented_db(db_path: str = DB_DEFAULT_PATH):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS statement_metrics;
        DROP TABLE IF EXISTS financial_statements;
        DROP TABLE IF EXISTS metrics;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE financial_statements (
            statement_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER NOT NULL,
            statement_type TEXT    NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE statement_metrics (
            statement_id INTEGER NOT NULL,
            metric_id    INTEGER NOT NULL,
            amount       REAL    NOT NULL,
            unit         TEXT    NOT NULL DEFAULT 'million_usd',
            PRIMARY KEY (statement_id, metric_id),
            FOREIGN KEY (statement_id) REFERENCES financial_statements(statement_id),
            FOREIGN KEY (metric_id)    REFERENCES metrics(metric_id)
        )
        """
    )

    # Insert metrics and capture the generated IDs
    metric_id_map = {}
    for name, desc in METRICS:
        cur.execute(
            "INSERT INTO metrics (name, description) VALUES (?, ?)", (name, desc)
        )
        metric_id_map[name] = cur.lastrowid

    # Utility to fabricate a random but plausible amount for noisy metrics
    def random_amount(base: float) -> float:
        # produce value within ±20% of base
        spread = base * 0.2
        return round(base + random.uniform(-spread, spread), 1)

    # Insert statements and associated metric amounts
    for year in YEARS:
        for st_type in ("income", "balance", "cash_flow"):
            cur.execute(
                "INSERT INTO financial_statements (year, statement_type) VALUES (?, ?)",
                (year, st_type),
            )
            statement_id = cur.lastrowid

            # Determine base figures
            base_factor = 950 + (year - 2008) * 30  # just to vary trend upwards

            # Insert metric rows
            for metric_name in metric_id_map:
                m_id = metric_id_map[metric_name]

                if metric_name == "net_revenue" and st_type == "income":
                    # We only care about net_revenue for income statements; others get noise.
                    if year in TARGET_NET_REVENUE:
                        amount = TARGET_NET_REVENUE[year]
                    else:
                        amount = random_amount(base_factor)
                else:
                    amount = random_amount(base_factor * 1.5)

                cur.execute(
                    """
                    INSERT INTO statement_metrics (statement_id, metric_id, amount, unit)
                    VALUES (?, ?, ?, 'million_usd')
                    """,
                    (statement_id, m_id, amount),
                )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
