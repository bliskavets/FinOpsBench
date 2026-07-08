import argparse
import os
import random
import sqlite3
from typing import Dict, List, Tuple

"""
Synthetic Database Generator (augmented version)
----------------------------------------------
This **augmented** generator deliberately produces a *busier* and more
normalized schema than the original `synthetic_db_generator.py`.  It introduces
additional tables, extra (irrelevant) segments, and a metric-dictionary layer.
The true nuggets of information required to answer the financial‐analysis task
are still present but are now buried in a richer data landscape.

Schema (ER-like overview)
-------------------------
segments
    id   INTEGER  PK
    name TEXT
    status TEXT            -- e.g. "active", "discontinued"

years
    id   INTEGER  PK
    fiscal_year INTEGER UNIQUE

metrics
    id   INTEGER  PK
    code TEXT UNIQUE        -- e.g. "NET_SALES"
    nice_name TEXT          -- human friendly label

financial_values
    segment_id INTEGER  FK -> segments.id
    year_id    INTEGER  FK -> years.id
    metric_id  INTEGER  FK -> metrics.id
    value      REAL
    PRIMARY KEY (segment_id, year_id, metric_id)

The *only* rows strictly needed for the downstream calculation are:
    segment  = "Glass (Discontinued)"
    year     = 2016
    metrics  = "NET_SALES" and "INCOME_FROM_OPERATIONS"
    values   = 908  and 111 (in millions USD respectively)

Everything else (additional segments, years, metrics, random values) serves to
make tool selection / reasoning harder for an LLM agent.
"""

# ---------------------------------------------------------------------------
# Deterministic RNG so that regeneration yields byte-identical results.
# ---------------------------------------------------------------------------
random.seed(42)

# -----------------------------
# Core reference data
# -----------------------------
KEY_SEGMENT = "Glass (Discontinued)"  # the segment that matters for the task
KEY_METRICS: Dict[str, str] = {
    "NET_SALES": "Net Sales",
    "INCOME_FROM_OPERATIONS": "Income From Operations",
    "NET_GAINS": "Net Gains on Divestitures of Businesses",
    "TAX_EXPENSE": "Income Tax Expense",
    "DISC_OPS_NET": "Income from Discontinued Operations – Net of Tax",
}

# Facts straight from the report ( *millions USD* )
GLASS_2016_VALUES: Dict[str, float] = {
    "NET_SALES": 908.0,
    "INCOME_FROM_OPERATIONS": 111.0,
    "NET_GAINS": 421.0,
    "TAX_EXPENSE": 202.0,
    "DISC_OPS_NET": 330.0,
}

# Additional distracting segments & metrics
DISTRACTION_SEGMENTS: List[str] = [
    "Performance Coatings",
    "Industrial Coatings",
    "Aerospace",
]

EXTRA_METRICS = {
    "R_AND_D": "Research & Development Expense",
    "CAPEX": "Capital Expenditure",
    "HEADCOUNT": "Average Employee Headcount",
}

# Years to populate (glass segment only has 2016-2018 values but we populate
# 2014-2019 for noise purposes)
YEARS: List[int] = [2014, 2015, 2016, 2017, 2018, 2019]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_dir(path: str):
    """Delete existing DB so that regeneration is deterministic."""
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE segments (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL
        );

        CREATE TABLE years (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE metrics (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            code       TEXT NOT NULL UNIQUE,
            nice_name  TEXT NOT NULL
        );

        CREATE TABLE financial_values (
            segment_id INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            value      REAL,
            PRIMARY KEY (segment_id, year_id, metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (year_id)    REFERENCES years(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        );
        """
    )


def _insert_reference_data(cur: sqlite3.Cursor):
    # Segments
    segments_to_insert = [(KEY_SEGMENT, "discontinued")] + [
        (s, "active") for s in DISTRACTION_SEGMENTS
    ]
    cur.executemany("INSERT INTO segments (name, status) VALUES (?, ?);", segments_to_insert)

    # Years
    cur.executemany(
        "INSERT INTO years (fiscal_year) VALUES (?);", [(y,) for y in YEARS]
    )

    # Metrics – union of KEY_METRICS and EXTRA_METRICS
    metric_rows: List[Tuple[str, str]] = [
        *KEY_METRICS.items(),
        *EXTRA_METRICS.items(),
    ]
    cur.executemany(
        "INSERT INTO metrics (code, nice_name) VALUES (?, ?);", metric_rows
    )


def _get_id(cur: sqlite3.Cursor, table: str, key_col: str, key_val):
    cur.execute(f"SELECT id FROM {table} WHERE {key_col} = ?;", (key_val,))
    row = cur.fetchone()
    return row[0]


def _populate_financial_values(cur: sqlite3.Cursor):
    """Insert the glass-segment true values plus lots of random noise."""

    # Resolve IDs for later use
    glass_seg_id = _get_id(cur, "segments", "name", KEY_SEGMENT)
    metric_code_to_id = {
        code: _get_id(cur, "metrics", "code", code)
        for code in (*KEY_METRICS.keys(), *EXTRA_METRICS.keys())
    }
    year_to_id = {
        yr: _get_id(cur, "years", "fiscal_year", yr)
        for yr in YEARS
    }

    # 1. Insert *real* values for glass segment (2016, 2017, 2018)
    real_years = {2016: GLASS_2016_VALUES,
                  2017: {
                      "NET_SALES": 217.0,
                      "INCOME_FROM_OPERATIONS": 30.0,
                  },
                  2018: {
                      "NET_SALES": 2014.0,
                      "INCOME_FROM_OPERATIONS": 21.0,
                  },}

    for yr, metric_map in real_years.items():
        for m_code, val in metric_map.items():
            cur.execute(
                """INSERT INTO financial_values (segment_id, year_id, metric_id, value)
                   VALUES (?, ?, ?, ?);""",
                (
                    glass_seg_id,
                    year_to_id[yr],
                    metric_code_to_id[m_code],
                    val,
                ),
            )

    # 2. Insert **random noise** for:
    #    – Glass segment other metrics/years
    #    – Other segments *all* metrics/years

    def rand_val(metric_code: str) -> float:
        """Generate some plausible but irrelevant number."""
        if metric_code in {"NET_SALES"}:
            return round(random.uniform(500, 3000), 1)
        elif metric_code in {"INCOME_FROM_OPERATIONS"}:
            return round(random.uniform(20, 500), 1)
        elif metric_code == "HEADCOUNT":
            return random.randint(50, 5000)
        else:
            return round(random.uniform(10, 800), 1)

    # (a) Glass segment – fill remaining metrics/years with junk
    for yr in YEARS:
        for m_code in metric_code_to_id.keys():
            # Skip already inserted real datapoints
            if yr in real_years and m_code in real_years[yr]:
                continue
            cur.execute(
                "INSERT INTO financial_values (segment_id, year_id, metric_id, value) VALUES (?, ?, ?, ?);",
                (
                    glass_seg_id,
                    year_to_id[yr],
                    metric_code_to_id[m_code],
                    rand_val(m_code),
                ),
            )

    # (b) Other segments – dense random population
    for seg_name in DISTRACTION_SEGMENTS:
        seg_id = _get_id(cur, "segments", "name", seg_name)
        for yr in YEARS:
            for m_code in metric_code_to_id.keys():
                cur.execute(
                    "INSERT INTO financial_values (segment_id, year_id, metric_id, value) VALUES (?, ?, ?, ?);",
                    (
                        seg_id,
                        year_to_id[yr],
                        metric_code_to_id[m_code],
                        rand_val(m_code),
                    ),
                )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def create_database(path: str):
    _ensure_dir(path)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_reference_data(cur)
    _populate_financial_values(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with a richer schema and distractor data."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
