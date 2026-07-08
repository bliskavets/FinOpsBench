import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* database generator builds on the minimal schema created in the
previous step by introducing additional entities, relationships, and many more
rows that are **not** needed to answer the target question.  The goal is to make
retrieving the required information (net-revenue growth for Entergy Wholesale
Commodities between 2012 and 2013) a multi-hop exercise and to increase the
chance that an uninformed agent is distracted by irrelevant data.

Schema (ER-style) – all primary keys are single-column unless noted otherwise.

1. companies
   • company_id      INTEGER  PK
   • name            TEXT UNIQUE NOT NULL

2. segments
   • segment_id      INTEGER  PK
   • company_id      INTEGER  FK → companies(company_id)
   • segment_name    TEXT NOT NULL

3. financial_metrics
   • metric_id       INTEGER  PK
   • metric_name     TEXT UNIQUE NOT NULL  -- e.g. ‘net_revenue’, ‘gross_profit’

4. financials  -- *fact* table with a composite primary key
   • segment_id      INTEGER  FK → segments(segment_id)
   • fiscal_year     INTEGER
   • metric_id       INTEGER  FK → financial_metrics(metric_id)
   • amount_million  REAL               -- stored in USD millions
   PRIMARY KEY (segment_id, fiscal_year, metric_id)

Populated data highlights:
   • One company   : “Entergy Corporation”.
   • Three segments: “Wholesale Commodities” (target), “Transmission”,
                    “Retail Electric”.  Only the first is ultimately relevant.
   • Three metrics : ‘net_revenue’ (target), plus two decoys ‘gross_revenue’ &
                    ‘operating_income’.
   • FY data from 2010-2015 for each segment/metric (mostly random values).

Despite the larger schema, the **correct** answer is still derivable by:
   1. Locating the company & segment IDs.
   2. Looking up ‘net_revenue’ metric ID.
   3. Fetching 2012 & 2013 amounts from financials.
   4. Calculating percentage change.
"""

def _execute_many(cur, stmt: str, rows: List[Tuple]):
    """Utility to executemany with basic error handling."""
    try:
        cur.executemany(stmt, rows)
    except sqlite3.IntegrityError as exc:
        # Idempotency: drop then re-insert if script re-run
        raise RuntimeError("Integrity error while populating synthetic DB") from exc


def create_augmented_database(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables (if any) for repeatability
    cur.executescript(
        """
        DROP TABLE IF EXISTS financials;
        DROP TABLE IF EXISTS financial_metrics;
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE segments (
            segment_id   INTEGER PRIMARY KEY,
            company_id   INTEGER NOT NULL,
            segment_name TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE financial_metrics (
            metric_id    INTEGER PRIMARY KEY,
            metric_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financials (
            segment_id     INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            metric_id      INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            PRIMARY KEY (segment_id, fiscal_year, metric_id),
            FOREIGN KEY (segment_id)  REFERENCES segments(segment_id),
            FOREIGN KEY (metric_id)   REFERENCES financial_metrics(metric_id)
        );
        """
    )

    # Insert single company
    cur.execute(
        "INSERT INTO companies (company_id, name) VALUES (?, ?)",
        (1, "Entergy Corporation"),
    )

    # Insert segments (include distracting ones)
    segments = [
        (1, 1, "Wholesale Commodities"),  # The target segment
        (2, 1, "Transmission"),
        (3, 1, "Retail Electric"),
    ]
    _execute_many(cur, "INSERT INTO segments VALUES (?, ?, ?);", segments)

    # Insert financial metrics (one relevant + two distractors)
    metrics = [
        (1, "net_revenue"),
        (2, "gross_revenue"),
        (3, "operating_income"),
    ]
    _execute_many(cur, "INSERT INTO financial_metrics VALUES (?, ?);", metrics)

    # Helper to fabricate numbers that look realistic but keep true target values
    def fabricate_amount(base: float, drift_per_year: float, year_offset: int) -> float:
        return round(base + drift_per_year * year_offset, 2)

    financial_rows: List[Tuple] = []

    # Years to populate
    years = list(range(2010, 2016))

    # Populate segment 1 – Wholesale Commodities
    true_net_rev = {2012: 1854.0, 2013: 1802.0}
    for yr in years:
        # net_revenue
        if yr in true_net_rev:
            amount = true_net_rev[yr]
        else:
            # fabricate plausible figures drifting downward slightly over time
            amount = fabricate_amount(1900.0, -25.0, yr - 2010)
        financial_rows.append((1, yr, 1, amount))
        # decoy metrics
        financial_rows.append((1, yr, 2, amount * 1.15))  # gross_revenue > net
        financial_rows.append((1, yr, 3, amount * 0.12))  # operating_income ~12%

    # Populate other segments with entirely irrelevant (random-ish) data
    import random
    random.seed(42)
    for seg_id in (2, 3):
        for yr in years:
            base = random.uniform(500, 1200)
            drift = random.uniform(-30, 30)
            net_amount = fabricate_amount(base, drift, yr - 2010)
            financial_rows.append((seg_id, yr, 1, net_amount))
            financial_rows.append((seg_id, yr, 2, net_amount * 1.18))
            financial_rows.append((seg_id, yr, 3, net_amount * 0.15))

    # Bulk insert
    _execute_many(
        cur,
        "INSERT INTO financials (segment_id, fiscal_year, metric_id, amount_million) VALUES (?, ?, ?, ?);",
        financial_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
