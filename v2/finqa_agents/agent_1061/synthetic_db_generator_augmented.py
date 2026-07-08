import argparse
import os
import random
import sqlite3
from pathlib import Path

""" 
Augmented Synthetic Finance DB Generator
---------------------------------------
Compared with the minimal version, this generator creates a *richer* schema and
fills it with significantly more data so that the correct information is now a
small needle in a much larger haystack.  The structure is still deliberately
simple (plain SQLite) but split into several inter-related tables and stuffed
with noisy data that could potentially mislead a reasoning agent.

Schema overview
===============
segments          : Master list of business segments
segment_aliases   : Many-to-one mapping of human aliases to the master segment id
metrics           : Master list of financial metrics (e.g. operating_income, revenue)
financial_results : Facts table (segment_id, metric_id, year, value)

The data now contains:
  • 7 segments (only one is relevant)
  • 6 different metrics (only one is relevant)
  • Values for years 2001-2010 (but the QA task needs 2005 & 2006 only)

Even for the correct segment/metric, *additional* irrelevant years are stored so
that a naïve agent might pick up a wrong base/target value.  All numbers for
irrelevant segments/metrics are randomly generated and bear no meaning.
"""
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = "synthetic_finance.db"

# Core ground-truth numbers needed for the task (USD, in thousands as in the
# original table)
GT_OPERATING_INCOME = {
    2004: 71336.0,
    2005: 123715.0,
    2006: 302644.0,
}

# ---------------------------------------------------------------------------
# Helper builders
# ---------------------------------------------------------------------------

def build_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS segment_aliases (
            alias        TEXT PRIMARY KEY,
            segment_id   INTEGER NOT NULL REFERENCES segments(segment_id)
        );

        CREATE TABLE IF NOT EXISTS metrics (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financial_results (
            segment_id   INTEGER NOT NULL REFERENCES segments(segment_id),
            metric_id    INTEGER NOT NULL REFERENCES metrics(metric_id),
            year         INTEGER NOT NULL,
            value        REAL    NOT NULL,
            PRIMARY KEY (segment_id, metric_id, year)
        );
        """
    )


def seed_reference_tables(cur: sqlite3.Cursor) -> dict:
    """Insert master data and return dictionaries for id lookup."""
    # Segments – include decoys
    segments = [
        "transaction_processing_services",  # <- ground-truth segment
        "retail_banking",
        "wealth_management",
        "corporate_payments",
        "insurance_services",
        "investment_banking",
        "consumer_lending",
    ]

    cur.executemany("INSERT OR IGNORE INTO segments (name) VALUES (?);", [(s,) for s in segments])

    cur.execute("SELECT segment_id, name FROM segments;")
    seg_map = {name: seg_id for seg_id, name in cur.fetchall()}

    # Aliases (multiple names for the real one + noise for decoys)
    aliases = [
        ("tps", seg_map["transaction_processing_services"]),
        ("transaction_processing", seg_map["transaction_processing_services"]),
        ("processing_services", seg_map["transaction_processing_services"]),
        # random alias noise
        ("rb", seg_map["retail_banking"]),
        ("wm", seg_map["wealth_management"]),
    ]
    cur.executemany("INSERT OR IGNORE INTO segment_aliases (alias, segment_id) VALUES (?, ?);", aliases)

    # Metrics – again include decoys
    metrics = [
        "operating_income",  # <- ground-truth metric
        "revenue",
        "net_earnings",
        "ebitda",
        "cost_of_revenues",
        "free_cash_flow",
    ]
    cur.executemany("INSERT OR IGNORE INTO metrics (name) VALUES (?);", [(m,) for m in metrics])

    cur.execute("SELECT metric_id, name FROM metrics;")
    met_map = {name: met_id for met_id, name in cur.fetchall()}

    return {"segment": seg_map, "metric": met_map}


def populate_data(cur: sqlite3.Cursor, ids: dict) -> None:
    """Fill the financial_results table with lots of noisy data + ground truth."""
    segment_ids = list(ids["segment"].values())
    metric_ids = list(ids["metric"].values())

    # 1. Insert *random* data for *every* (segment, metric) across 10 years
    random.seed(42)
    for seg_id in segment_ids:
        for met_id in metric_ids:
            for year in range(2001, 2011):
                # We will overwrite the ground-truth rows later
                value = random.uniform(50_000, 3_000_000)
                cur.execute(
                    "INSERT OR IGNORE INTO financial_results (segment_id, metric_id, year, value) VALUES (?, ?, ?, ?);",
                    (seg_id, met_id, year, value),
                )

    # 2. Overwrite with the *correct* operating income numbers for the relevant segment
    seg_id = ids["segment"]["transaction_processing_services"]
    met_id = ids["metric"]["operating_income"]
    for year, value in GT_OPERATING_INCOME.items():
        cur.execute(
            "REPLACE INTO financial_results (segment_id, metric_id, year, value) VALUES (?, ?, ?, ?);",
            (seg_id, met_id, year, value),
        )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance database with noisy decoy data.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Target path for the generated SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    db_path = Path(args.output)

    # Ensure containing directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re)build database
    if db_path.exists():
        db_path.unlink()  # start fresh every time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    build_schema(cur)
    id_maps = seed_reference_tables(cur)
    populate_data(cur, id_maps)

    conn.commit()
    conn.close()

    print(f"Augmented synthetic finance DB written to: {db_path}")


if __name__ == "__main__":
    main()
