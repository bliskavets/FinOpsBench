import argparse
import os
import sqlite3
from datetime import date, timedelta
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This **augmented** generator builds a noticeably more complex SQLite
schema than the initial one.  The same ground-truth numbers that are
needed to answer the question (long-term-debt total and grand total of
contractual obligations) are still present, but they are now stored in
multiple related tables.  Additional, distracting data is also
inserted so that an agent must select the correct path through the
schema to recover the relevant figures.

Schema overview
===============
1. obligation_categories
   id   INTEGER PRIMARY KEY
   name TEXT UNIQUE NOT NULL

2. obligations_summary  (one row per category)
   category_id INTEGER  (FK -> obligation_categories.id)
   total_amount REAL     -- in millions

3. obligations_by_term  (granular view by maturity bucket)
   category_id INTEGER   (FK)
   term_bucket TEXT      -- e.g. "less than 1 year", "1-3 years", etc.
   amount      REAL

4. company_meta         (noise / not needed for the answer)
   key   TEXT PRIMARY KEY
   value TEXT

5. market_risk_metrics  (more noise)
   metric_date DATE
   metric_name TEXT
   metric_value REAL

The required figures (4385.5 for long-term debt, 6097.1 for the grand
TOTAL) live in obligations_summary **and** are also decomposed across
obligations_by_term so that there is a consistent view if an agent
decides to aggregate the buckets instead of reading the summary.
"""

# Constants for the data we actually care about
LONG_TERM_DEBT_TOTAL = 4385.5  # millions
TOTAL_CONTRACTUAL_OBLIGATIONS = 6097.1  # millions

# The same term buckets as appear in the narrative
TERM_BUCKETS = [
    "less than 1 year",
    "1-3 years",
    "3-5 years",
    "more than 5 years",
]

# Decomposition of long-term debt & grand total across buckets so they
# sum perfectly to the figures above.  These numbers come from the
# original table.
LONG_TERM_DEBT_BY_BUCKET = {
    "less than 1 year": 153.9,
    "1-3 years": 757.1,
    "3-5 years": 2274.5,
    "more than 5 years": 1200.0,
}

TOTAL_BY_BUCKET = {
    "less than 1 year": 559.8,
    "1-3 years": 1357.1,
    "3-5 years": 2648.7,
    "more than 5 years": 1531.5,
}

# Extra, irrelevant categories to mislead careless agents
DISTRACTOR_CATEGORIES = {
    "marketing commitments": 510.2,
    "r&D partnerships": 192.4,
    "cloud services contracts": 342.0,
    "office renovation": 88.3,
}

# Helper to create noise data for the market_risk_metrics table

def _generate_market_risk_rows(days: int = 365):
    today = date.today()
    metrics = ["VaR", "LiquidityRatio", "FXSensitivity", "DV01"]
    for i in range(days):
        metric_date = today - timedelta(days=i)
        for metric in metrics:
            # generate a random float just for noise
            yield (metric_date.isoformat(), metric, round(random.uniform(0.1, 100.0), 4))


def create_db(db_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing objects so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS market_risk_metrics;
        DROP TABLE IF EXISTS company_meta;
        DROP TABLE IF EXISTS obligations_by_term;
        DROP TABLE IF EXISTS obligations_summary;
        DROP TABLE IF EXISTS obligation_categories;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE obligation_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE obligations_summary (
            category_id INTEGER NOT NULL,
            total_amount REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE obligations_by_term (
            category_id INTEGER NOT NULL,
            term_bucket TEXT    NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE company_meta (
            key   TEXT PRIMARY KEY,
            value TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE market_risk_metrics (
            metric_date   DATE,
            metric_name   TEXT,
            metric_value  REAL
        )
        """
    )

    # Insert categories (core + distractors + TOTAL row handled specially)
    categories = [
        "long-term debt",
        "interest",
        "operating leases",
        "data processing and maintenance",
        "other contractual obligations",
        "total",  # total will also be its own category for convenience
        *DISTRACTOR_CATEGORIES.keys(),
    ]

    cur.executemany(
        "INSERT INTO obligation_categories(name) VALUES (?)",
        [(c,) for c in categories],
    )

    # Helper to retrieve id by name quickly
    cur.execute("SELECT id, name FROM obligation_categories")
    id_lookup = {name: _id for _id, name in cur.fetchall()}

    # Insert obligations_summary rows for the categories we care about
    core_summary_data = {
        "long-term debt": LONG_TERM_DEBT_TOTAL,
        "interest": 1137.6,
        "operating leases": 226.6,
        "data processing and maintenance": 246.7,
        "other contractual obligations": 100.7,
        "total": TOTAL_CONTRACTUAL_OBLIGATIONS,
    }

    # Add distractor totals
    core_summary_data.update(DISTRACTOR_CATEGORIES)

    for name, amount in core_summary_data.items():
        cur.execute(
            "INSERT INTO obligations_summary(category_id, total_amount) VALUES (?, ?)",
            (id_lookup[name], amount),
        )

    # Insert bucketed data for the REAL categories (long-term debt and grand total)
    for bucket, amount in LONG_TERM_DEBT_BY_BUCKET.items():
        cur.execute(
            "INSERT INTO obligations_by_term(category_id, term_bucket, amount) VALUES (?, ?, ?)",
            (id_lookup["long-term debt"], bucket, amount),
        )

    for bucket, amount in TOTAL_BY_BUCKET.items():
        cur.execute(
            "INSERT INTO obligations_by_term(category_id, term_bucket, amount) VALUES (?, ?, ?)",
            (id_lookup["total"], bucket, amount),
        )

    # Add bucketed data for distractor categories with random splits so that
    # they sum to their total (pure noise)
    random.seed(42)
    for name in DISTRACTOR_CATEGORIES.keys():
        remaining = DISTRACTOR_CATEGORIES[name]
        parts = []
        for i, bucket in enumerate(TERM_BUCKETS):
            if i == len(TERM_BUCKETS) - 1:
                parts.append(remaining)  # whatever is left
            else:
                # random share but keep some money for later buckets
                share = round(random.uniform(0, remaining * 0.6), 1)
                parts.append(share)
                remaining -= share
        for bucket, amount in zip(TERM_BUCKETS, parts):
            cur.execute(
                "INSERT INTO obligations_by_term(category_id, term_bucket, amount) VALUES (?, ?, ?)",
                (id_lookup[name], bucket, amount),
            )

    # Insert company_meta noise
    meta_rows = [
        ("fiscal_year_end", "2012-12-31"),
        ("report_currency", "USD"),
        ("auditor", "Deloitte & Touche"),
    ]
    cur.executemany("INSERT INTO company_meta(key, value) VALUES (?, ?)", meta_rows)

    # Insert market risk noise rows
    cur.executemany(
        "INSERT INTO market_risk_metrics(metric_date, metric_name, metric_value) VALUES (?, ?, ?)",
        _generate_market_risk_rows(days=60),  # 60 days of noise is plenty
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance database"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
