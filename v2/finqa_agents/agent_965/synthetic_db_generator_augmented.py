import argparse
import os
import sqlite3
from datetime import date
import random

"""
synthetic_db_generator_augmented.py
===================================
Augmented version of the synthetic finance database generator.

Changes w.r.t. the *minimal* generator:
1.  A richer, normalised schema is used (plans, metrics_catalogue, plan_metrics,
    metric_values) so that answering the target question requires multiple
    hops / joins.
2.  Additional plans, fiscal-year slices and decoy metrics are inserted to
    increase the search space and therefore task difficulty for an LLM agent.
3.  The *essential* information that leads to the correct answer (FY-2018 data
    for the plan approved by "security_holders") is, of course, preserved.

Schema
------
plans                – master table, one row per plan
metrics_catalogue     – lookup table of allowed metric codes
plan_metrics          – identity table (one row per plan × fiscal-year × metric)
metric_values         – actual numeric values keyed by metric_id
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _remove_if_exists(path: str) -> None:
    """Delete a file if it exists so a fresh DB can be generated."""
    if os.path.exists(path):
        os.remove(path)


# ---------------------------------------------------------------------------
# Core generator logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str = "synthetic_finance.db") -> None:
    """Create the augmented SQLite database at *db_path*."""

    _remove_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enforce foreign-key constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # 1. plans
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plans (
            plan_id       INTEGER PRIMARY KEY,
            plan_name     TEXT NOT NULL,
            approval_type TEXT NOT NULL,   -- e.g. 'security_holders', 'board'
            inception_dt  TEXT NOT NULL    -- ISO-8601 date string
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. metrics_catalogue
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE metrics_catalogue (
            metric_code TEXT PRIMARY KEY,
            description TEXT NOT NULL
        );
        """
    )

    # Metric catalogue entries (two decoy metrics included)
    metrics = {
        "NUM_ISSUED": "Number of securities issued (column a)",
        "NUM_REMAINING": "Number of securities remaining available (column c)",
        "WAE_PRICE": "Weighted-average exercise price",
        # Decoy metrics – tempting but *irrelevant* for the final answer
        "NUM_CANCELLED": "Number of cancelled grants",  # decoy
        "NUM_EXERCISED": "Number of securities exercised",  # decoy
    }
    cur.executemany(
        "INSERT INTO metrics_catalogue(metric_code, description) VALUES (?, ?);",
        metrics.items(),
    )

    # ------------------------------------------------------------------
    # 3. plan_metrics and 4. metric_values
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plan_metrics (
            metric_id   INTEGER PRIMARY KEY,
            plan_id     INTEGER NOT NULL,
            metric_code TEXT    NOT NULL,
            fiscal_year INTEGER NOT NULL,
            FOREIGN KEY(plan_id)     REFERENCES plans(plan_id),
            FOREIGN KEY(metric_code) REFERENCES metrics_catalogue(metric_code)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_values (
            metric_id   INTEGER PRIMARY KEY,
            numeric_val REAL NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES plan_metrics(metric_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Convenience: function to insert a plan + its metrics in bulk
    # ------------------------------------------------------------------
    def add_plan(plan_id: int, name: str, approval: str, inception: date, yearly_data: dict) -> None:
        """Insert a plan and its per-year metric data.

        yearly_data → { fiscal_year: { metric_code: value, ... }, ... }
        """
        cur.execute(
            "INSERT INTO plans(plan_id, plan_name, approval_type, inception_dt) VALUES (?,?,?,?);",
            (plan_id, name, approval, inception.isoformat()),
        )

        for fy, metrics_dict in yearly_data.items():
            for m_code, val in metrics_dict.items():
                cur.execute(
                    "INSERT INTO plan_metrics(plan_id, metric_code, fiscal_year) VALUES (?,?,?);",
                    (plan_id, m_code, fy),
                )
                metric_id = cur.lastrowid
                cur.execute(
                    "INSERT INTO metric_values(metric_id, numeric_val) VALUES (?,?);",
                    (metric_id, val),
                )

    # ------------------------------------------------------------------
    # 3.1  – Target plan (approved by security holders, FY-2018 data)
    # ------------------------------------------------------------------
    TARGET_PLAN_ID = 101
    TARGET_FY = 2018

    add_plan(
        TARGET_PLAN_ID,
        "2018 Equity Compensation Plan",
        "security_holders",
        date(2018, 2, 1),
        {
            TARGET_FY: {
                "NUM_ISSUED": 1_471_449,
                "NUM_REMAINING": 3_578_241,
                "WAE_PRICE": 136.62,
                # Decoy metrics for extra noise
                "NUM_CANCELLED": 12_345,
                "NUM_EXERCISED": 543_210,
            },
            2019: {  # irrelevant follow-up year (extra noise)
                "NUM_ISSUED": 500_000,
                "NUM_REMAINING": 3_000_000,
                "WAE_PRICE": 145.12,
            },
        },
    )

    # ------------------------------------------------------------------
    # 3.2  – Additional random plans (noise)
    # ------------------------------------------------------------------
    random.seed(42)
    for plan_id in range(200, 205):
        yr_data = {}
        for fy in (2017, 2018, 2019):
            yr_data[fy] = {
                "NUM_ISSUED": random.randint(100_000, 1_000_000),
                "NUM_REMAINING": random.randint(100_000, 4_000_000),
                "WAE_PRICE": round(random.uniform(50, 250), 2),
            }
        add_plan(
            plan_id,
            f"Equity Incentive Plan {plan_id}",
            random.choice(["board", "compensation_committee"]),
            date(2017, random.randint(1, 12), random.randint(1, 28)),
            yr_data,
        )

    # ------------------------------------------------------------------
    # Finalise DB
    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
