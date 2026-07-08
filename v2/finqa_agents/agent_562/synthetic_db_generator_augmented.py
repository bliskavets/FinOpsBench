import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a richer synthetic SQLite database for the Aeronautics operating-profit
question.  The schema is intentionally more elaborate than in the minimal
version so that an agent must discover the correct path through a larger search
space of tables and rows.

Database file: synthetic_finance.db (configurable via --output)

Schema
======
1. segments
   id           INTEGER PRIMARY KEY AUTOINCREMENT
   name         TEXT UNIQUE NOT NULL                -- e.g. "Aeronautics"
   description  TEXT                                -- long-form blurb

2. annual_financials
   id                 INTEGER PRIMARY KEY AUTOINCREMENT
   segment_id         INTEGER NOT NULL              -- FK → segments(id)
   fiscal_year        INTEGER NOT NULL              -- 2012, 2013, ...
   net_sales          REAL                          -- millions USD
   operating_profit   REAL                          -- millions USD
   operating_margin   REAL                          -- percentage (11.1 for 11.1 %)
   backlog            REAL                          -- millions USD
   FOREIGN KEY (segment_id) REFERENCES segments(id)
   UNIQUE (segment_id, fiscal_year)

3. quarterly_financials  (noise / decoy table – not required for the answer)
   id                 INTEGER PRIMARY KEY AUTOINCREMENT
   segment_id         INTEGER NOT NULL
   fiscal_year        INTEGER NOT NULL
   quarter            INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4)
   metric             TEXT NOT NULL                -- e.g. "operating_profit"
   value              REAL NOT NULL
   FOREIGN KEY (segment_id) REFERENCES segments(id)

4. metric_definitions (decoy metadata table)
   metric             TEXT PRIMARY KEY
   unit               TEXT
   description        TEXT

Only the annual_financials table is strictly necessary to compute the desired
answer, but the presence of additional tables/rows increases environment
complexity.
"""

# ---------------------------------------------------------------------------
# Data to insert
# ---------------------------------------------------------------------------

SEGMENTS: List[Tuple[str, str]] = [
    ("Aeronautics", "Military aircraft: design, production & sustainment."),
    ("Missiles & Fire Control", "MFC segment: air & missile defense systems."),
    ("Rotary & Mission Systems", "RMS segment: helicopters, radar & sensors."),
    ("Space", "Space systems & satellite technologies."),
]

# Annual financial snapshot for selected segments/years.
# Values for Aeronautics are factual; others are synthetic noise.
ANNUAL_FIN_ROWS: List[Tuple[str, int, float, float, float, float]] = [
    #  segment_name, year, net_sales, operating_profit, op_margin, backlog
    ("Aeronautics", 2012, 14953.0, 1699.0, 11.4, 30100.0),
    ("Aeronautics", 2013, 14123.0, 1612.0, 11.4, 28000.0),
    ("Aeronautics", 2014, 14920.0, 1649.0, 11.1, 27600.0),
    # Extra years for Aeronautics (noise)
    ("Aeronautics", 2015, 15300.0, 1705.0, 11.1, 29000.0),
    # MFC sample rows (noise)
    ("Missiles & Fire Control", 2013, 7000.0, 1010.0, 14.4, 12000.0),
    ("Missiles & Fire Control", 2014, 7200.0, 1035.0, 14.4, 11850.0),
    # RMS sample rows (noise)
    ("Rotary & Mission Systems", 2013, 11000.0, 1220.0, 11.1, 21000.0),
    ("Rotary & Mission Systems", 2014, 11550.0, 1285.0, 11.1, 21500.0),
]

# Quarterly financials are generated randomly for added distraction; agents do
# not need them to obtain the answer.

def _generate_quarterly_rows(segment_id: int, year: int, annual_value: float, metric: str) -> List[Tuple[int, int, int, str, float]]:
    """Split an annual numeric value into four pseudo-random quarters."""
    # Simple random split preserving total value (with two decimal precision)
    remaining = annual_value
    quarters = []
    for q in range(1, 5):
        if q == 4:
            q_val = round(remaining, 2)
        else:
            # Allocate between 20-30 % of remaining each iteration
            share = random.uniform(0.20, 0.30)
            q_val = round(remaining * share, 2)
            remaining -= q_val
        quarters.append((segment_id, year, q, metric, q_val))
    return quarters


# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # Start fresh for reproducibility

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-key enforcement
    cur.execute("PRAGMA foreign_keys = ON;")

    # 1. segments table
    cur.execute(
        """
        CREATE TABLE segments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    # 2. annual_financials table
    cur.execute(
        """
        CREATE TABLE annual_financials (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id       INTEGER NOT NULL,
            fiscal_year      INTEGER NOT NULL,
            net_sales        REAL,
            operating_profit REAL,
            operating_margin REAL,
            backlog          REAL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            UNIQUE (segment_id, fiscal_year)
        );
        """
    )

    # 3. quarterly_financials table
    cur.execute(
        """
        CREATE TABLE quarterly_financials (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            quarter      INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
            metric       TEXT NOT NULL,
            value        REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    # 4. metric_definitions table (pure metadata)
    cur.execute(
        """
        CREATE TABLE metric_definitions (
            metric       TEXT PRIMARY KEY,
            unit         TEXT,
            description  TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert segment rows first
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO segments (name, description) VALUES (?, ?);",
        SEGMENTS,
    )

    # Build a quick lookup from segment name → id
    cur.execute("SELECT id, name FROM segments;")
    seg_lookup = {name: seg_id for seg_id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert annual financial rows
    # ------------------------------------------------------------------
    annual_rows_with_fk = []
    quarterly_rows = []  # collect decoy rows for quarterly table
    for seg_name, year, ns, op, opm, backlog in ANNUAL_FIN_ROWS:
        seg_id = seg_lookup[seg_name]
        annual_rows_with_fk.append((seg_id, year, ns, op, opm, backlog))

        # Generate quarterly splits for net_sales & operating_profit (noise)
        quarterly_rows.extend(_generate_quarterly_rows(seg_id, year, ns, "net_sales"))
        quarterly_rows.extend(_generate_quarterly_rows(seg_id, year, op, "operating_profit"))

    cur.executemany(
        """
        INSERT INTO annual_financials (
            segment_id, fiscal_year, net_sales, operating_profit, operating_margin, backlog)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        annual_rows_with_fk,
    )

    # ------------------------------------------------------------------
    # Insert quarterly decoy rows
    # ------------------------------------------------------------------
    cur.executemany(
        """
        INSERT INTO quarterly_financials (
            segment_id, fiscal_year, quarter, metric, value)
        VALUES (?, ?, ?, ?, ?);
        """,
        quarterly_rows,
    )

    # ------------------------------------------------------------------
    # Insert metric definitions (metadata only)
    # ------------------------------------------------------------------
    metric_defs = [
        ("net_sales", "USD millions", "Total net sales recorded for the period."),
        ("operating_profit", "USD millions", "Earnings before interest & taxes."),
        ("operating_margin", "percentage", "Operating profit divided by net sales."),
        ("backlog", "USD millions", "Customer orders not yet delivered (year-end)."),
    ]
    cur.executemany(
        "INSERT INTO metric_definitions (metric, unit, description) VALUES (?, ?, ?);",
        metric_defs,
    )

    # Finalize
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with multiple tables.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    random.seed(42)  # deterministic pseudo-randomness
    create_database(Path(args.output))
