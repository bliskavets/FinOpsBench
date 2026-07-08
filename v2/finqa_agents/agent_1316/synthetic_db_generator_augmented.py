import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
-------------------------------------------------------------------------------
synthetic_db_generator_augmented.py
-------------------------------------------------------------------------------
This script builds an *augmented* SQLite database that is intentionally more
complex than the minimal database created in the earlier step.  The goal is to
introduce additional relational structure (multiple tables, multiple years,
additional investments, and metrics stored in a long-format table) so that an
agent must navigate a less straightforward path to obtain the numbers needed to
answer the original question:

    "In 2012 what was the ratio of the BM&FBOVESPA S.A. fair value to the
     cost basis?"

Key aspects of the augmented schema:

1.  A central `investments` dimension table stores canonical information about
    each equity investment (name, country, sector, etc.).  Names are *unique*
    and other metadata is added purely for distraction.

2.  A long-format `investment_metrics` fact table stores *one metric per row*.
    The columns are:
        (investment_id, year, metric_name, metric_value_millions)
    where `metric_name` can take values such as 'cost_basis', 'fair_value',
    'carrying_value', etc.  This design forces agents to (i) identify the
    correct investment ID, and (ii) query for *two separate rows* — one for the
    fair-value figure and one for the cost-basis figure — before computing the
    ratio.

3.  Extra investments, extra years (2010-2013), and extra metrics are inserted
    to create plausible but irrelevant distractors.
-------------------------------------------------------------------------------
"""

INVESTMENTS: List[Dict[str, str]] = [
    {
        "name": "bm&fbovespa s.a .",
        "sector": "Exchange",
        "country": "Brazil",
    },
    {
        "name": "bolsa mexicana de valores s.a.b . de c.v .",
        "sector": "Exchange",
        "country": "Mexico",
    },
    {
        "name": "imarex asa",
        "sector": "Exchange",
        "country": "Norway",
    },
    # ------------------ Irrelevant (distractor) investments ------------------
    {
        "name": "london stock exchange group plc",
        "sector": "Exchange",
        "country": "United Kingdom",
    },
    {
        "name": "deutsche boerse ag",
        "sector": "Exchange",
        "country": "Germany",
    },
]

# Helper type for metrics
MetricRow = Tuple[str, int, str, float]  # (investment_name, year, metric, value)

# Core disclosure numbers for 2012 (truth source for the target answer)
CORE_METRICS_2012: List[MetricRow] = [
    ("bm&fbovespa s.a .", 2012, "cost_basis", 262.9),
    ("bm&fbovespa s.a .", 2012, "fair_value", 690.6),
    ("bm&fbovespa s.a .", 2012, "carrying_value", 690.6),
    ("bm&fbovespa s.a .", 2012, "unrealized_gain_net_of_tax", 271.4),

    ("bolsa mexicana de valores s.a.b . de c.v .", 2012, "cost_basis", 17.3),
    ("bolsa mexicana de valores s.a.b . de c.v .", 2012, "fair_value", 29.3),
    ("bolsa mexicana de valores s.a.b . de c.v .", 2012, "carrying_value", 29.3),
    ("bolsa mexicana de valores s.a.b . de c.v .", 2012, "unrealized_gain_net_of_tax", 7.6),

    ("imarex asa", 2012, "cost_basis", 1.8),
    ("imarex asa", 2012, "fair_value", 1.8),
    ("imarex asa", 2012, "carrying_value", 1.8),
    ("imarex asa", 2012, "unrealized_gain_net_of_tax", 1.1),
]

# Add fabricated (but realistic-looking) metrics for 2010, 2011, 2013 to create
# clutter.  These have no bearing on the target answer.
DISTRACTOR_METRICS: List[MetricRow] = []

import random
random.seed(42)  # Deterministic pseudo-random values for reproducibility

YEARS = [2010, 2011, 2013]
METRIC_NAMES = ["cost_basis", "fair_value", "carrying_value", "unrealized_gain_net_of_tax"]

for inv in INVESTMENTS:
    for y in YEARS:
        base = random.uniform(50, 800)  # some arbitrary starting point
        for m in METRIC_NAMES:
            # Slightly tweak the base to create plausible relationships
            if m == "cost_basis":
                value = round(base, 1)
            elif m == "fair_value":
                value = round(base * random.uniform(0.8, 1.5), 1)
            elif m == "carrying_value":
                value = round(base * random.uniform(0.8, 1.5), 1)
            else:  # unrealized gain net of tax
                value = round(abs(random.uniform(-50, 200)), 1)
            DISTRACTOR_METRICS.append((inv["name"], y, m, value))

ALL_METRICS: List[MetricRow] = CORE_METRICS_2012 + DISTRACTOR_METRICS


# ---------------------------------------------------------------------------
# Schema creation helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            sector TEXT,
            country TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investment_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value_millions REAL NOT NULL,
            FOREIGN KEY (investment_id) REFERENCES investments(id)
        );
        """
    )

    # Helpful indexes for faster lookups (esp. by tools)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_metrics_investment_year ON investment_metrics(investment_id, year);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_metrics_name ON investment_metrics(metric_name);")

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def populate_investments(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert rows into `investments` and return a mapping name -> id."""
    cur = conn.cursor()
    insert_stmt = "INSERT OR IGNORE INTO investments (name, sector, country) VALUES (?, ?, ?);"
    for row in INVESTMENTS:
        cur.execute(insert_stmt, (row["name"], row["sector"], row["country"]))
    conn.commit()

    cur.execute("SELECT id, name FROM investments;")
    return {name: _id for _id, name in cur.fetchall()}


def populate_metrics(conn: sqlite3.Connection, name_to_id: Dict[str, int]):
    cur = conn.cursor()
    insert_stmt = (
        "INSERT INTO investment_metrics (investment_id, year, metric_name, metric_value_millions) "
        "VALUES (?, ?, ?, ?);"
    )
    for (inv_name, year, metric, value) in ALL_METRICS:
        inv_id = name_to_id[inv_name]
        cur.execute(insert_stmt, (inv_id, year, metric, value))
    conn.commit()


# ---------------------------------------------------------------------------
# Top-level builder
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        mapping = populate_investments(conn)
        populate_metrics(conn, mapping)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database (SQLite).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"[synthetic_db_generator_augmented] Database generated at {args.output}")


if __name__ == "__main__":
    main()
