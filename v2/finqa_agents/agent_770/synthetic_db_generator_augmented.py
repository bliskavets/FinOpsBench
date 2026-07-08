import argparse
import os
import sqlite3
from typing import Dict, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script produces an *augmented* SQLite database that is intentionally more
complex than the minimal database created in step-2.  The additional tables and
rows serve two purposes:
  1.  Force an agent to perform multiple hops / joins to eventually locate the
      required data.
  2.  Introduce distracting but realistic looking financial information so that
      naïve agents may take an incorrect path.

Schema overview
===============

1.  segments
        id              INTEGER  PK
        segment_name    TEXT     (e.g. "corporate/other")

2.  metrics
        id              INTEGER  PK
        canonical_name  TEXT     (e.g. "total operating expenses")
        display_name    TEXT     (pretty name as it might appear in a report)

3.  fiscal_years
        id              INTEGER  PK
        year            INTEGER  (e.g. 2018)
        description     TEXT     (optional note)

4.  metric_values
        id              INTEGER  PK
        metric_id       FK -> metrics(id)
        segment_id      FK -> segments(id)
        fiscal_year_id  FK -> fiscal_years(id)
        unit            TEXT     (e.g. "USD_millions")
        value           REAL     (numeric value in the given unit)

Only by navigating through *segments -> metrics -> fiscal_years -> metric_values*
can an agent extract the two numbers (for 2016 and 2018) required to compute
"percentage change in total operating expenses between 2016 and 2018 for the
corporate/other segment".
"""

###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS metric_values;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name  TEXT NOT NULL UNIQUE,
            display_name    TEXT
        );

        CREATE TABLE fiscal_years (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE metric_values (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id      INTEGER NOT NULL,
            segment_id     INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            unit           TEXT NOT NULL,
            value          REAL NOT NULL,
            FOREIGN KEY(metric_id)      REFERENCES metrics(id),
            FOREIGN KEY(segment_id)     REFERENCES segments(id),
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )
    conn.commit()


def insert_dimension_rows(conn: sqlite3.Connection) -> Tuple[Dict[str, int], Dict[str, int], Dict[int, int]]:
    """Populate dimension tables and return mappings for convenience."""
    cur = conn.cursor()

    # --- segments -----------------------------------------------------------
    segments = [
        "corporate/other",
        "institutional clients",
        "global consumer",
    ]
    segment_ids = {}
    for seg in segments:
        cur.execute("INSERT INTO segments (segment_name) VALUES (?)", (seg,))
        segment_ids[seg] = cur.lastrowid

    # --- metrics ------------------------------------------------------------
    metric_defs = {
        "total operating expenses": "Total Operating Expenses",
        "net interest revenue": "Net Interest Revenue",
        "non-interest revenue": "Non-Interest Revenue",
        "total revenues net of interest expense": "Total Revenues (Net of Interest Expense)",
    }
    metric_ids = {}
    for canonical, display in metric_defs.items():
        cur.execute(
            "INSERT INTO metrics (canonical_name, display_name) VALUES (?,?)",
            (canonical.lower(), display),
        )
        metric_ids[canonical.lower()] = cur.lastrowid

    # --- fiscal years -------------------------------------------------------
    fiscal_years = [2015, 2016, 2017, 2018, 2019]
    fiscal_year_ids = {}
    for yr in fiscal_years:
        cur.execute(
            "INSERT INTO fiscal_years (year, description) VALUES (?,?)",
            (yr, f"Fiscal year ending 31-Dec-{yr}"),
        )
        fiscal_year_ids[yr] = cur.lastrowid

    conn.commit()
    return segment_ids, metric_ids, fiscal_year_ids


def populate_metric_values(conn: sqlite3.Connection, segment_ids, metric_ids, fiscal_year_ids):
    """Insert fact rows into metric_values (both relevant and distracting)."""
    cur = conn.cursor()

    def add(metric: str, segment: str, year: int, value: float):
        cur.execute(
            """
            INSERT INTO metric_values (metric_id, segment_id, fiscal_year_id, unit, value)
            VALUES (?,?,?,?,?)
            """,
            (
                metric_ids[metric.lower()],
                segment_ids[segment],
                fiscal_year_ids[year],
                "USD_millions",
                value,
            ),
        )

    # ---------------------------------------------------------------------
    # Ground-truth values for CORPORATE/OTHER ‑- these are NECESSARY.
    # ---------------------------------------------------------------------
    add("total operating expenses", "corporate/other", 2016, 5042.0)
    add("total operating expenses", "corporate/other", 2017, 3814.0)  # not directly needed but realistic
    add("total operating expenses", "corporate/other", 2018, 2272.0)

    # ---------------------------------------------------------------------
    # Distracting (irrelevant) data – same metric but DIFFERENT segment
    # ---------------------------------------------------------------------
    import random
    random.seed(2024)

    for year in (2016, 2017, 2018):
        add("total operating expenses", "institutional clients", year, random.uniform(10000, 15000))
        add("total operating expenses", "global consumer", year, random.uniform(15000, 20000))

    # ---------------------------------------------------------------------
    # Additional distracting metrics across all segments / years
    # ---------------------------------------------------------------------
    for metric in ["net interest revenue", "non-interest revenue", "total revenues net of interest expense"]:
        for seg in segment_ids.keys():
            for yr in (2015, 2016, 2017, 2018, 2019):
                add(metric, seg, yr, random.uniform(1000, 20000))

    conn.commit()


def generate_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        segment_ids, metric_ids, fiscal_year_ids = insert_dimension_rows(conn)
        populate_metric_values(conn, segment_ids, metric_ids, fiscal_year_ids)
    finally:
        conn.close()


###############################################################################
# Entrypoint
###############################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)
