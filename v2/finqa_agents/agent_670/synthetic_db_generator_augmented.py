import argparse
import os
import sqlite3
import random
from datetime import datetime

"""
Augmented synthetic database generator (step 5).

This script expands the minimal DB created in step 2 into a richer schema so
that retrieving the final answer requires more indirections / joins while
keeping the ground-truth data intact.

Schema overview
---------------
1. restricted_stock_figures
       id               INTEGER PRIMARY KEY AUTOINCREMENT
       year             INTEGER               -- fiscal year (e.g. 2008)
       figure_type      TEXT                  -- e.g. "expense", "unrecognised"
       amount_million   REAL                  -- value expressed in millions

   Only the record with (year=2008, figure_type='expense') is strictly
   necessary for the answer, but we populate the table with additional rows
   and figure types to act as distractors.

2. esp_plan_policy
       policy_name      TEXT PRIMARY KEY      -- e.g. "max_purchase_percentage"
       policy_value     REAL                  -- numerical value

   We store the "20" percent limit under `max_purchase_percentage` together
   with a few unrelated policies to increase noise.

3. misc_financials (pure distraction – never used by the correct plan)
       id               INTEGER PRIMARY KEY AUTOINCREMENT
       year             INTEGER
       metric_name      TEXT
       metric_value     REAL

The DB is still small enough to be inspected manually but sufficiently
complex to make naïve agents struggle.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def ensure_parent_dir(path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def _populate_restricted_stock_figures(cur):
    # Core data extracted from the scenario
    core_records = [
        (2008, "expense", 5.7),
        (2008, "unrecognised", 15.2),
        (2008, "vested_value", 4.1),
        (2007, "expense", 2.7),
        (2007, "vested_value", 1.7),
        (2006, "expense", 1.6),
        (2006, "vested_value", 1.4),
    ]

    # Inject a handful of noise rows (random years / figure types)
    random.seed(42)
    noise_years = [2005, 2004, 2003, 2002]
    figure_types = ["expense", "unrecognised", "vested_value", "accrual"]
    for y in noise_years:
        for f in figure_types:
            # skip generating duplicates for plausible combinations we already have
            if (y, f) in [(r[0], r[1]) for r in core_records]:
                continue
            amount = round(random.uniform(0.5, 3.0), 2)
            core_records.append((y, f, amount))

    cur.executemany(
        """
        INSERT INTO restricted_stock_figures(year, figure_type, amount_million)
        VALUES (?,?,?);
        """,
        core_records,
    )


def _populate_esp_plan_policy(cur):
    records = [
        ("max_purchase_percentage", 20),      # <- value required by the task
        ("max_purchase_amount_thousand", 25), # distractor
        ("lookback_discount_percent", 15),
    ]
    cur.executemany(
        "INSERT INTO esp_plan_policy(policy_name, policy_value) VALUES(?,?);",
        records,
    )


def _populate_misc_financials(cur):
    random.seed(123)
    metrics = ["roe", "roa", "de_ratio", "current_ratio"]
    rows = []
    for yr in range(2000, 2009):
        for m in metrics:
            rows.append((yr, m, round(random.uniform(0.1, 20), 2)))
    cur.executemany(
        "INSERT INTO misc_financials(year, metric_name, metric_value) VALUES (?,?,?);",
        rows,
    )


# ---------------------------------------------------------------------------
# DB builder
# ---------------------------------------------------------------------------

def build_augmented_db(path: str):
    ensure_parent_dir(path)

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()

        # Drop existing schema (idempotent regeneration)
        cur.executescript(
            """
            DROP TABLE IF EXISTS restricted_stock_figures;
            DROP TABLE IF EXISTS esp_plan_policy;
            DROP TABLE IF EXISTS misc_financials;
            """
        )

        # Create tables
        cur.execute(
            """
            CREATE TABLE restricted_stock_figures (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                year            INTEGER NOT NULL,
                figure_type     TEXT    NOT NULL,
                amount_million  REAL    NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE esp_plan_policy (
                policy_name   TEXT PRIMARY KEY,
                policy_value  REAL NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE misc_financials (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                year          INTEGER NOT NULL,
                metric_name   TEXT    NOT NULL,
                metric_value  REAL    NOT NULL
            );
            """
        )

        # Populate data
        _populate_restricted_stock_figures(cur)
        _populate_esp_plan_policy(cur)
        _populate_misc_financials(cur)

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    start = datetime.now()
    build_augmented_db(args.output)
    elapsed = (datetime.now() - start).total_seconds()
    print(f"[augmented-db] SQLite file created at '{args.output}' in {elapsed:.2f}s.")


if __name__ == "__main__":
    main()
