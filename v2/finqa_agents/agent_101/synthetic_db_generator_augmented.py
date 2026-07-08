import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script produces a *richer* SQLite database than the minimal version used
in the basic environment.  The goal is to make reasoning slightly more
involved by splitting data across multiple interconnected tables and by
populating additional, potentially distracting, segments/metrics/years.

Schema (Entity-Relationship)
============================
Segments
    segment_id INTEGER  primary-key
    name       TEXT     unique NOT NULL          e.g. "Aeronautics"

Metrics
    metric_id  INTEGER  primary-key
    segment_id INTEGER  FK → Segments.segment_id
    name       TEXT     NOT NULL                 e.g. "operating_profit"
                                                e.g. "net_sales"
    UNIQUE(segment_id, name)

MetricValues
    metric_value_id INTEGER primary-key
    metric_id       INTEGER FK → Metrics.metric_id
    year            INTEGER NOT NULL
    value           REAL    NOT NULL
    UNIQUE(metric_id, year)

The answer to the target question (growth rate of operating profit for the
Aeronautics segment between 2010 and 2011) is still derivable, yet an agent
must now:
    • identify the correct segment (id) in *Segments*
    • identify the correct metric (id) in *Metrics*
    • fetch two yearly values from *MetricValues*

Additional noise is introduced via extra segments (e.g. "Space", "Missiles")
with their own metrics and random values.
"""

# ---------------------------------------------------------------------------
# Deterministic pseudo-random helper so that every run generates the same DB
# ---------------------------------------------------------------------------
_RANDOM_SEED = 42
random.seed(_RANDOM_SEED)


# ---------------------------------------------------------------------------
# Configuration for data generation
# ---------------------------------------------------------------------------
SEGMENT_NAMES: List[str] = [
    "Aeronautics",
    "Space",
    "Missiles & Fire Control",
    "Rotary & Mission Systems",
]

METRIC_TYPES: List[str] = [
    "operating_profit",
    "net_sales",
    "operating_margin",
    "backlog",
]

YEARS: List[int] = [2009, 2010, 2011, 2012, 2013]

# Ground-truth operating-profit numbers for Aeronautics used by the task
AERONAUTICS_OPERATING_PROFIT = {
    2010: 1498.0,
    2011: 1630.0,
    2012: 1699.0,
}


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS Segments (
            segment_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );"""
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS Metrics (
            metric_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            name       TEXT NOT NULL,
            UNIQUE(segment_id, name),
            FOREIGN KEY(segment_id) REFERENCES Segments(segment_id)
        );"""
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS MetricValues (
            metric_value_id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id       INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            value           REAL    NOT NULL,
            UNIQUE(metric_id, year),
            FOREIGN KEY(metric_id) REFERENCES Metrics(metric_id)
        );"""
    )


def insert_segments(cur: sqlite3.Cursor) -> dict:
    """Insert segments and return mapping name → id."""
    seg_id_map = {}
    for name in SEGMENT_NAMES:
        cur.execute("INSERT INTO Segments(name) VALUES (?);", (name,))
        seg_id_map[name] = cur.lastrowid
    return seg_id_map


def insert_metrics(cur: sqlite3.Cursor, seg_id_map: dict) -> dict:
    """Insert metrics for each segment; return {(segment, metric) → metric_id}."""
    metric_id_map = {}
    for seg_name, seg_id in seg_id_map.items():
        for metric_name in METRIC_TYPES:
            cur.execute(
                "INSERT INTO Metrics(segment_id, name) VALUES (?, ?);",
                (seg_id, metric_name),
            )
            metric_id_map[(seg_name, metric_name)] = cur.lastrowid
    return metric_id_map


def generate_random_value(metric_name: str, base: float) -> float:
    """Produce a pseudo-random but metric-specific value around *base*."""
    spread = {
        "operating_profit": 300.0,
        "net_sales": 5000.0,
        "operating_margin": 2.0,  # percent
        "backlog": 8000.0,
    }[metric_name]
    return round(base + random.uniform(-spread, spread), 1)


def insert_metric_values(cur: sqlite3.Cursor, metric_id_map: dict):
    """Populate MetricValues across YEARS for every (segment, metric)."""
    for (seg_name, metric_name), metric_id in metric_id_map.items():
        for year in YEARS:
            # Special case: Aeronautics operating_profit has ground-truth numbers
            if seg_name == "Aeronautics" and metric_name == "operating_profit":
                if year in AERONAUTICS_OPERATING_PROFIT:
                    value = AERONAUTICS_OPERATING_PROFIT[year]
                else:
                    # If year not provided, fall back to random generation
                    value = generate_random_value(metric_name, base=1600.0)
            else:
                # create different base per metric_name for variety
                default_base = {
                    "operating_profit": 1000.0,
                    "net_sales": 10000.0,
                    "operating_margin": 10.0,
                    "backlog": 20000.0,
                }[metric_name]
                # adjust base slightly per segment to diversify
                adj_base = default_base + 200 * (hash(seg_name) % 5)
                value = generate_random_value(metric_name, base=adj_base)

            cur.execute(
                "INSERT OR IGNORE INTO MetricValues(metric_id, year, value) VALUES (?, ?, ?);",
                (metric_id, year, value),
            )


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def create_database(db_path: str):
    # Remove old DB if present so that successive runs are deterministic
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)

    seg_id_map = insert_segments(cur)
    metric_id_map = insert_metrics(cur, seg_id_map)
    insert_metric_values(cur, metric_id_map)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Filename for the generated SQLite database",
    )
    args = parser.parse_args()

    # Ensure the output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    create_database(args.output)
    print(f"Augmented synthetic finance DB created at: {args.output}")


if __name__ == "__main__":
    main()
