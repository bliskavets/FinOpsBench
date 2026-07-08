"""synthetic_db_generator_augmented.py
---------------------------------------------------------------------
Augmented version of the synthetic finance‐domain database generator.

The goal of this version is to make the schema and data landscape more
realistic and therefore harder to navigate for a tool-calling agent.

Key design decisions
====================
1. Normalised Schema
   a.  entities              – master list of companies / indices
   b.  metric_types          – lookup table for the kinds of metrics we can
                               store (e.g., cumulative_total_return,
                               dividend_yield, …)
   c.  performance_metrics   – fact table keyed by (entity_id, year,
                               metric_type_id) with the metric *value*.

2. Noise Columns / Rows
   •  We deliberately add several *irrelevant* entities and metrics to force
      the agent to pick the right metric_type ("cumulative_total_return") and
      ignore distractors such as dividend yield, share price, P/E ratio, etc.
   •  We also extend the time-series beyond 2015 for some—but not all—
      entities.  As a result, the *latest common year* of cumulative returns
      for JPMorgan Chase and the KBW Bank Index remains **2015**, yet the agent
      must verify the overlap instead of naïvely grabbing the latest year that
      exists for either entity.

The database is written to the location provided via --output (default:
"synthetic_finance.db").
---------------------------------------------------------------------"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ----------------------------------------------------------------------------
# Schema helpers
# ----------------------------------------------------------------------------

DDL_STATEMENTS: List[str] = [
    """
    CREATE TABLE IF NOT EXISTS entities (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        name     TEXT    NOT NULL UNIQUE,
        category TEXT    NOT NULL                 -- e.g., 'company', 'index'
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS metric_types (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        code        TEXT    NOT NULL UNIQUE,  -- machine-friendly (snake_case)
        description TEXT    NOT NULL          -- human description
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS performance_metrics (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_id      INTEGER NOT NULL REFERENCES entities(id),
        year           INTEGER NOT NULL,
        metric_type_id INTEGER NOT NULL REFERENCES metric_types(id),
        value          REAL    NOT NULL,
        UNIQUE(entity_id, year, metric_type_id)
    );
    """,
]

# ----------------------------------------------------------------------------
# Seed data
# ----------------------------------------------------------------------------

ENTITIES: List[Tuple[str, str]] = [
    ("jpmorgan chase", "company"),
    ("kbw bank index", "index"),
    ("s&p 500 index", "index"),
    ("s&p financial index", "index"),
    # Noise entities
    ("acme corp", "company"),
    ("globex banking group", "company"),
]

METRIC_TYPES: Dict[str, str] = {
    "cumulative_total_return": "Cumulative total return – assumes \n        $100 invested on 2010-12-31, dividends reinvested.",
    "dividend_yield": "Annual dividend yield (%)",  # noise
    "pe_ratio": "Price-to-earnings ratio",          # noise
}

# Cumulative total return data (the only relevant metric for the task)
_CTR_DATA: Dict[str, Dict[int, float]] = {
    "jpmorgan chase": {
        2010: 100.00,
        2011:  80.03,
        2012: 108.98,
        2013: 148.98,
        2014: 163.71,
        2015: 177.40,
        # Add extra years (noise)
        2016: 185.67,
        2017: 213.90,
    },
    "kbw bank index": {
        2010: 100.00,
        2011:  76.82,
        2012: 102.19,
        2013: 140.77,
        2014: 153.96,
        2015: 154.71,
        # Stop at 2015 so that 2015 remains latest common year
    },
    "s&p financial index": {
        2010: 100.00,
        2011:  82.94,
        2012: 106.78,
        2013: 144.79,
        2014: 166.76,
        2015: 164.15,
    },
    "s&p 500 index": {
        2010: 100.00,
        2011: 102.11,
        2012: 118.44,
        2013: 156.78,
        2014: 178.22,
        2015: 180.67,
    },
    # Noise entities with fabricated CTR numbers
    "acme corp": {
        2010: 100.00,
        2011: 110.50,
        2012: 95.30,
        2013: 130.10,
        2014: 145.00,
        2015: 160.00,
        2016: 158.50,
    },
    "globex banking group": {
        2010: 100.00,
        2011:  90.20,
        2012:  99.10,
        2013: 105.00,
        2014: 120.55,
        2015: 140.30,
        2016: 150.00,
        2017: 155.00,
    },
}

# Noise metrics (dividend_yield, pe_ratio) – only a subset of years
_NOISE_METRIC_DATA: List[Tuple[str, str, int, float]] = [
    ("jpmorgan chase", "dividend_yield", 2015, 2.50),
    ("jpmorgan chase", "pe_ratio",       2015, 12.8),
    ("kbw bank index", "dividend_yield", 2015, 1.90),
    ("s&p 500 index",   "pe_ratio",       2015, 19.5),
    ("acme corp",       "dividend_yield", 2015, 0.00),
]

# ----------------------------------------------------------------------------
# Functions
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    for ddl in DDL_STATEMENTS:
        cur.execute(ddl)
    conn.commit()


def seed_entities(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert rows into entities table and return mapping name -> id."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO entities (name, category) VALUES (?, ?);",
        ENTITIES,
    )
    conn.commit()
    cur.execute("SELECT id, name FROM entities;")
    return {name: eid for eid, name in cur.fetchall()}


def seed_metric_types(conn: sqlite3.Connection) -> Dict[str, int]:
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO metric_types (code, description) VALUES (?, ?);",
        [(code, desc) for code, desc in METRIC_TYPES.items()],
    )
    conn.commit()
    cur.execute("SELECT id, code FROM metric_types;")
    return {code: mid for mid, code in cur.fetchall()}


def seed_performance_metrics(
    conn: sqlite3.Connection,
    entity_map: Dict[str, int],
    metric_type_map: Dict[str, int],
) -> None:
    data_rows: List[Tuple[int, int, int, float]] = []

    # Add CTR rows
    ctr_id = metric_type_map["cumulative_total_return"]
    for entity_name, year_values in _CTR_DATA.items():
        eid = entity_map[entity_name]
        for year, value in year_values.items():
            data_rows.append((eid, year, ctr_id, value))

    # Add noise metric rows
    for entity_name, metric_code, year, value in _NOISE_METRIC_DATA:
        eid = entity_map[entity_name]
        mid = metric_type_map[metric_code]
        data_rows.append((eid, year, mid, value))

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR IGNORE INTO performance_metrics
            (entity_id, year, metric_type_id, value)
        VALUES (?, ?, ?, ?);
        """,
        data_rows,
    )
    conn.commit()


# ----------------------------------------------------------------------------
# Main entry-point
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite database to create/overwrite",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time for reproducibility

    conn = sqlite3.connect(db_path)

    # Build schema and seed data
    create_schema(conn)
    entity_map = seed_entities(conn)
    metric_type_map = seed_metric_types(conn)
    seed_performance_metrics(conn, entity_map, metric_type_map)

    conn.close()
    print(f"Augmented synthetic database generated at '{db_path}'.")


if __name__ == "__main__":
    main()
