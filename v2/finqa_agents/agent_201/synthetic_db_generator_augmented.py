import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Augmented synthetic database generator for the Entergy net-revenue growth
scenario.

The goal of the augmented version is to introduce extra structure and noise so
that the agent must perform a multi-hop reasoning chain to reach the correct
answer.

Schema
======
companies
---------
company_id   INTEGER PRIMARY KEY
name         TEXT UNIQUE NOT NULL

yearly_net_revenue_baseline
---------------------------
company_id   INTEGER  -- FK to companies.company_id
year         INTEGER  -- fiscal year
baseline     REAL     -- baseline net revenue BEFORE period-specific adjustments
PRIMARY KEY (company_id, year)

revenue_adjustments
-------------------
adjustment_id INTEGER PRIMARY KEY
company_id    INTEGER  -- FK to companies.company_id
year          INTEGER  -- fiscal year the adjustment applies to
label         TEXT     -- human readable description of the adjustment
amount        REAL     -- signed value in millions (positive or negative)

supplementary_metrics   ("noise" table that is irrelevant for the correct plan)
---------------------
metric_id    INTEGER PRIMARY KEY
company_id   INTEGER
year         INTEGER
metric_name  TEXT
metric_value REAL

Rationale
---------
  • 2003 final net revenue will NOT be stored directly.  It must be computed as
    baseline_2002 + Σ(adjustments_2003).
  • Extra companies and irrelevant financial metrics are inserted to add
    distractors.
"""

def build_database(db_path: str) -> None:  # noqa: D401
    """Create the SQLite database at *db_path* with augmented schema/data."""
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Re-create from scratch for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE yearly_net_revenue_baseline (
            company_id INTEGER,
            year       INTEGER,
            baseline   REAL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE revenue_adjustments (
            adjustment_id INTEGER PRIMARY KEY,
            company_id    INTEGER,
            year          INTEGER,
            label         TEXT,
            amount        REAL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE supplementary_metrics (
            metric_id    INTEGER PRIMARY KEY,
            company_id   INTEGER,
            year         INTEGER,
            metric_name  TEXT,
            metric_value REAL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate data
    # ------------------------------------------------------------------
    companies = [
        (1, "Entergy Corporation"),
        (2, "Acme Energy"),
        (3, "Global Power Inc.")
    ]
    cur.executemany("INSERT INTO companies (company_id, name) VALUES (?, ?);", companies)

    # Baseline net revenue figures (in millions USD)
    baseline_rows = [
        # Entergy
        (1, 2002, 4209.6),  # actual net revenue for 2002 (used as baseline)
        (1, 2003, 4209.6),  # starting baseline for 2003 before adjustments
        # Noise companies
        (2, 2002, 1234.0),
        (2, 2003, 1300.0),
        (3, 2002, 2560.0),
        (3, 2003, 2700.0),
    ]
    cur.executemany(
        "INSERT INTO yearly_net_revenue_baseline (company_id, year, baseline) VALUES (?, ?, ?);",
        baseline_rows,
    )

    # Helper: adjustments list for Entergy 2003 from the scenario table
    entergy_2003_adjustments: List[Tuple[int, int, str, float]] = [
        (1, 2003, "Base rate increases", 66.2),
        (1, 2003, "Base rate decreases", -23.3),
        (1, 2003, "Deferred fuel cost revisions", 56.2),
        (1, 2003, "Asset retirement obligation", 42.9),
        (1, 2003, "Net wholesale revenue", 23.2),
        (1, 2003, "March 2002 AR settlement agreement", -154.0),
        (1, 2003, "Other", -6.3),
    ]

    # Add noise: random adjustments for other companies and years
    random_adjustments: List[Tuple[int, int, str, float]] = []
    for company_id in (2, 3):
        for yr in (2002, 2003):
            for label in ("Fuel surcharge", "Storm damage reserve", "Tax credit", "Emission costs"):
                # Random small adjustments
                amount = round(random.uniform(-50, 50), 1)
                random_adjustments.append((company_id, yr, label, amount))

    # Combine and insert with automatic adjustment_id
    cur.executemany(
        """
        INSERT INTO revenue_adjustments (company_id, year, label, amount)
        VALUES (?, ?, ?, ?);
        """,
        entergy_2003_adjustments + random_adjustments,
    )

    # Supplementary (irrelevant) metrics
    for company_id in (1, 2, 3):
        for yr in (2002, 2003):
            for metric_name in ("EBITDA", "Total assets", "Free cash flow"):
                metric_value = round(random.uniform(500, 5000), 2)
                cur.execute(
                    """
                    INSERT INTO supplementary_metrics (company_id, year, metric_name, metric_value)
                    VALUES (?, ?, ?, ?);
                    """,
                    (company_id, yr, metric_name, metric_value),
                )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for Entergy scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()
