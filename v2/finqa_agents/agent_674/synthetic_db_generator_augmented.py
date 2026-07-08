import argparse
import sqlite3
import os
from typing import Dict, Any, List, Tuple

"""
This augmented database generator intentionally introduces additional tables, columns and
rows that are *not* required to answer the question but that realistically mimic a more
complete tax-reporting environment.  The correct information is still present, but now it
is hidden among extra years, extra metrics and various segment / region breakdowns so that
the path to the answer requires the agent to pick the right metric for the relevant years
and to ignore the noise.

Schema overview
===============

1. fiscal_years
   -------------
   id   INTEGER primary key
   year INTEGER unique not null (e.g. 2012)

2. tax_metrics
   -----------
   id           INTEGER primary key
   metric_name  TEXT unique not null                -- e.g. "effective income tax rate on continuing operations"

3. tax_values
   -----------
   year_id     INTEGER  references fiscal_years(id)
   metric_id   INTEGER  references tax_metrics(id)
   value       REAL     -- numeric representation; for rates store plain numbers (74 == 74%)
   note        TEXT     -- free-form comment that can be ignored for the task
   PRIMARY KEY (year_id, metric_id)

4. segment_tax_values            (completely irrelevant distraction)
   -------------------
   id          INTEGER primary key
   year_id     INTEGER  references fiscal_years(id)
   segment     TEXT
   eff_tax_rt  REAL
   comment     TEXT

The answer – i.e. the effective income tax rates for 2011 and 2012 – is stored in
`tax_values` for the corresponding metric.  All other tables / rows are decoys.
"""

# ---------------------------------------------------------------------------
# Synthetic data to insert
# ---------------------------------------------------------------------------

def _base_data() -> Tuple[List[int], Dict[str, Dict[int, float]]]:
    """Return (years_list, metric -> year -> value) for the core dataset."""
    years = [2010, 2011, 2012, 2013]  # add two extra years as noise

    metric_to_values = {
        #  Values are *rates* expressed as simple numbers, not fractions.
        "effective income tax rate on continuing operations": {
            2010: 65.0,   # fabricated noise
            2011: 61.0,   # real value from scenario
            2012: 74.0,   # real value from scenario
            2013: 68.0    # fabricated noise
        },
        # Additional irrelevant metrics (noise)
        "statutory rate applied to income from continuing operations before income taxes": {
            2010: 35.0,
            2011: 35.0,
            2012: 35.0,
            2013: 35.0
        },
        "effects of foreign operations including foreign tax credits": {
            2010: 9.0,
            2011: 6.0,
            2012: 18.0,
            2013: 11.0
        },
        "adjustments to valuation allowances": {
            2010: 15.0,
            2011: 14.0,
            2012: 21.0,
            2013: 17.0
        },
        "tax law changes": {
            2010: 2.0,
            2011: 1.0,
            2012: 2.0,
            2013: 4.0
        },
    }
    return years, metric_to_values


def _insert_core_data(cur: sqlite3.Cursor):
    """Populate fiscal_years, tax_metrics and tax_values tables with core data."""
    years, metric_to_values = _base_data()

    # Insert years and keep mapping year -> id
    year_id_map = {}
    for y in years:
        cur.execute("INSERT INTO fiscal_years(year) VALUES (?)", (y,))
        year_id_map[y] = cur.lastrowid

    # Insert metrics and keep mapping
    metric_id_map = {}
    for metric in metric_to_values.keys():
        cur.execute("INSERT INTO tax_metrics(metric_name) VALUES (?)", (metric,))
        metric_id_map[metric] = cur.lastrowid

    # Insert values
    for metric, year_values in metric_to_values.items():
        m_id = metric_id_map[metric]
        for year, value in year_values.items():
            y_id = year_id_map[year]
            cur.execute(
                "INSERT INTO tax_values(year_id, metric_id, value, note) VALUES (?,?,?,?)",
                (y_id, m_id, value, "synthetic record"),
            )


def _insert_segment_data(cur: sqlite3.Cursor):
    """Fill the distraction table segment_tax_values with random-ish data."""
    import random, itertools

    # Fetch all year ids
    cur.execute("SELECT id, year FROM fiscal_years")
    year_rows = cur.fetchall()

    segments = ["Upstream", "Downstream", "Corporate", "Chemical"]

    for y_id, _ in year_rows:
        for seg in segments:
            cur.execute(
                "INSERT INTO segment_tax_values(year_id, segment, eff_tax_rt, comment) VALUES (?,?,?,?)",
                (y_id, seg, random.uniform(25.0, 120.0), "irrelevant segment data"),
            )


# ---------------------------------------------------------------------------
# DB construction entry point
# ---------------------------------------------------------------------------

def build_augmented_db(path: str):
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.executescript(
        """
        CREATE TABLE fiscal_years (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE tax_metrics (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE tax_values (
            year_id     INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL NOT NULL,
            note        TEXT,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES fiscal_years(id) ON DELETE CASCADE,
            FOREIGN KEY (metric_id) REFERENCES tax_metrics(id)  ON DELETE CASCADE
        );

        -- Distraction table: segmented data that is *not* required to answer
        CREATE TABLE segment_tax_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id    INTEGER NOT NULL,
            segment    TEXT NOT NULL,
            eff_tax_rt REAL NOT NULL,
            comment    TEXT,
            FOREIGN KEY (year_id) REFERENCES fiscal_years(id) ON DELETE CASCADE
        );
        """
    )

    # Populate with both relevant and irrelevant data
    _insert_core_data(cur)
    _insert_segment_data(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance SQLite database"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
