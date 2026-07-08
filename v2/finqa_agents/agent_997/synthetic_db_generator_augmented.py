"""
synthetic_db_generator_augmented.py
----------------------------------
Builds a *richer* SQLite database than the minimal version used in step-2.  The
schema is intentionally more normalised and contains extra, irrelevant data so
that an agent must reason through additional hops (and avoid red-herrings) to
locate the figures needed for the task:

    "What was the average aeronautics 2019 operating profit from 2013 to 2015?"

Schema (v2 – augmented):
    business_segments (
        segment_id      INTEGER PRIMARY KEY,
        name            TEXT UNIQUE NOT NULL,
        description     TEXT
    )

    fiscal_years (
        year            INTEGER PRIMARY KEY,
        comment         TEXT               -- could store notes about the year
    )

    metric_definitions (
        metric_code     TEXT PRIMARY KEY,
        metric_name     TEXT NOT NULL
    )

    financial_metrics (
        segment_id      INTEGER REFERENCES business_segments(segment_id),
        year            INTEGER REFERENCES fiscal_years(year),
        metric_code     TEXT    REFERENCES metric_definitions(metric_code),
        value           REAL,
        PRIMARY KEY (segment_id, year, metric_code)
    )

The *financial_metrics* table is the only place where numeric values live.  All
other tables act as indirection layers.

Along with the relevant aeronautics data for 2013-2015 we insert lots of noise:
– additional business segments (Missiles, Space) with their own random figures.
– additional years (2011-2012 & 2016-2017) that the agent must ignore.
– extra metrics (net_sales, operating_margin, backlog) that are not needed.

NOTE: We purposefully do NOT import or reference any of the earlier v1
      database; this script creates a fresh, standalone file.
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Constants – seed data we *need* for the correct answer --------------------
# ---------------------------------------------------------------------------
AERONAUTICS_OP_PROFITS: Dict[int, float] = {
    2013: 1612.0,
    2014: 1649.0,
    2015: 1681.0,
}

# Other (irrelevant) segments & metrics will be filled with pseudo-random
# numbers so that query-surfacing becomes harder for the agent.
RNG = random.Random(42)  # deterministic noise

SEGMENTS: List[Tuple[int, str, str]] = [
    (1, "Aeronautics", "Military aircraft, UAVs and related tech."),
    (2, "Missiles", "Missile and fire-control systems."),
    (3, "Space", "Satellite and space exploration systems."),
]

YEARS: List[int] = [2011, 2012, 2013, 2014, 2015, 2016, 2017]

METRICS: List[Tuple[str, str]] = [
    ("NET_SALES", "Net sales (millions USD)"),
    ("OPER_PROFIT", "Operating profit (millions USD)"),
    ("OPER_MARGIN", "Operating margin (decimal)"),
    ("BACKLOG", "Backlog at year-end (millions USD)"),
]

# ---------------------------------------------------------------------------
# Helper functions -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _random_value(metric_code: str) -> float:
    """Generate a pseudo-random value for *noise* rows based on metric type."""
    if metric_code == "NET_SALES":
        return RNG.uniform(5000, 30000)
    if metric_code == "OPER_PROFIT":
        return RNG.uniform(400, 3000)
    if metric_code == "OPER_MARGIN":
        return round(RNG.uniform(0.05, 0.20), 3)
    if metric_code == "BACKLOG":
        return RNG.uniform(10000, 50000)
    raise ValueError(metric_code)


def create_augmented_db(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # always start clean for reproducibility

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Build schema ---------------------------------------------------
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE business_segments (
            segment_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL,
            description  TEXT
        );

        CREATE TABLE fiscal_years (
            year     INTEGER PRIMARY KEY,
            comment  TEXT
        );

        CREATE TABLE metric_definitions (
            metric_code TEXT PRIMARY KEY,
            metric_name TEXT NOT NULL
        );

        CREATE TABLE financial_metrics (
            segment_id  INTEGER,
            year        INTEGER,
            metric_code TEXT,
            value       REAL,
            PRIMARY KEY (segment_id, year, metric_code),
            FOREIGN KEY (segment_id)  REFERENCES business_segments(segment_id),
            FOREIGN KEY (year)        REFERENCES fiscal_years(year),
            FOREIGN KEY (metric_code) REFERENCES metric_definitions(metric_code)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2) Seed core dimension tables ------------------------------------
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO business_segments VALUES (?,?,?)",
        SEGMENTS,
    )

    cur.executemany(
        "INSERT INTO fiscal_years VALUES (?, NULL)",
        [(yr,) for yr in YEARS],
    )

    cur.executemany(
        "INSERT INTO metric_definitions VALUES (?,?)",
        METRICS,
    )

    # ------------------------------------------------------------------
    # 3) Insert fact rows (financial_metrics) ---------------------------
    # ------------------------------------------------------------------
    records: List[Tuple[int, int, str, float]] = []

    for segment_id, segment_name, _ in SEGMENTS:
        for year in YEARS:
            for metric_code, _metric_name in METRICS:
                # If this is aeronautics operating profit for 2013-2015, use the *true* values.
                if (
                    segment_name == "Aeronautics"
                    and metric_code == "OPER_PROFIT"
                    and year in AERONAUTICS_OP_PROFITS
                ):
                    value = AERONAUTICS_OP_PROFITS[year]
                else:
                    value = _random_value(metric_code)

                records.append((segment_id, year, metric_code, value))

    cur.executemany(
        "INSERT INTO financial_metrics VALUES (?,?,?,?)",
        records,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite file should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
