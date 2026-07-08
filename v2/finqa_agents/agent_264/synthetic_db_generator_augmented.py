import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *harder* version of the synthetic finance database.  
Instead of storing the equity-method revenues inside a single, easy-to-query
 table, figures are now buried inside a generic "financial_data" fact table
 that references a separate "metrics" dimension table.  Additional, irrelevant
 metrics and noisy data are added to increase the search space and mislead
 naïve agents.

Schema overview (star-schema-like):

1. metrics
   - metric_code      TEXT PRIMARY KEY   (e.g., "EQ_REV")
   - description      TEXT               Human-readable label

2. financial_data
   - metric_code      TEXT               FK → metrics(metric_code)
   - year             INTEGER            e.g., 2001
   - value_million    REAL              (amount in USD millions)
   - PRIMARY KEY(metric_code, year)

Only by (i) identifying the correct metric_code in *metrics* and then (ii)
joining into *financial_data* can an agent recover the desired revenue
numbers for 2001 and 2002.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create tables *metrics* and *financial_data*."""
    cur.execute(
        """
        CREATE TABLE metrics (
            metric_code   TEXT PRIMARY KEY,
            description   TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_data (
            metric_code   TEXT NOT NULL,
            year          INTEGER NOT NULL,
            value_million REAL    NOT NULL,
            PRIMARY KEY(metric_code, year),
            FOREIGN KEY(metric_code) REFERENCES metrics(metric_code)
        );
        """
    )


def _insert_metrics(cur: sqlite3.Cursor) -> None:
    """Insert the metric definitions, including many decoys."""
    metric_rows: List[Tuple[str, str]] = [
        ("EQ_REV", "Revenues from ≤50 %-owned investments accounted for under the equity method"),  # target metric
        ("EQ_OP_INC", "Operating income from ≤50 %-owned equity-method investments"),
        ("EQ_NET_INC", "Net income from ≤50 %-owned equity-method investments"),
        ("CON_REV", "Consolidated revenues – fully owned subsidiaries"),
        ("CON_CASH", "Consolidated operating cash flow"),
        ("TOT_ASSETS", "Total assets – consolidated"),
        ("MISC_METRIC_1", "Some irrelevant KPI #1"),
        ("MISC_METRIC_2", "Some irrelevant KPI #2"),
    ]
    cur.executemany("INSERT INTO metrics(metric_code, description) VALUES (?, ?);", metric_rows)


def _insert_financial_data(cur: sqlite3.Cursor) -> None:
    """Populate the fact table with target data *plus* plenty of noise."""
    # Target values for the question -----------------------------
    target_values = {
        2000: 6241,
        2001: 6147,
        2002: 2832,
    }
    financial_rows: List[Tuple[str, int, float]] = [
        ("EQ_REV", year, val) for year, val in target_values.items()
    ]

    # Generate noisy decoy data for other metrics and years.
    random.seed(42)
    decoy_metric_codes = [
        "EQ_OP_INC",
        "EQ_NET_INC",
        "CON_REV",
        "CON_CASH",
        "TOT_ASSETS",
        "MISC_METRIC_1",
        "MISC_METRIC_2",
    ]
    decoy_years = [1999, 2000, 2001, 2002, 2003]

    for code in decoy_metric_codes:
        for yr in decoy_years:
            # Avoid duplicate (code, year) that might clash with our target rows
            if code == "EQ_REV" and yr in target_values:
                continue
            # Rough magnitude differentiation: assets are huge, misc small, etc.
            base = {
                "EQ_OP_INC": 1500,
                "EQ_NET_INC": 800,
                "CON_REV": 12000,
                "CON_CASH": 2000,
                "TOT_ASSETS": 30000,
                "MISC_METRIC_1": 42,
                "MISC_METRIC_2": 77,
            }[code]
            # Add some random noise so values look realistic but not identical across years.
            noisy_val = base * (1 + random.uniform(-0.2, 0.2))
            financial_rows.append((code, yr, round(noisy_val, 2)))

    cur.executemany(
        "INSERT INTO financial_data(metric_code, year, value_million) VALUES (?, ?, ?);",
        financial_rows,
    )


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str = "synthetic_finance.db") -> None:
    """Create (or replace) the augmented SQLite database at *db_path*."""
    # Always start from a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_metrics(cur)
    _insert_financial_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database for the equity-method revenue question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic database successfully created at {args.output}")
