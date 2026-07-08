"""synthetic_db_generator_augmented.py

Creates a *richer* SQLite database than the minimal version produced in
step-2.  The aim is to lengthen the reasoning chain an agent must follow in
order to obtain the required cash-conversion-cycle figures.

Schema (high-level)
===================
1. metrics                – catalogue of every metric (e.g. DSO, DIO, DPO …).
   id INTEGER  PRIMARY KEY
   name TEXT     UNIQUE NOT NULL

2. yearly_metric_values   – value of a given metric in a particular year.
   year       INTEGER  NOT NULL  -- fiscal year, e.g. 2016
   metric_id  INTEGER  NOT NULL  -- FK → metrics.id
   value      REAL     NOT NULL  -- the metric expressed in *days*
   PRIMARY KEY (year, metric_id)

Extra, *irrelevant* metrics and years are inserted to increase the search
space so that a naïve averaging over all years / all metrics yields an incorrect
answer.

The data that **does** matter (and is consistent with the scenario) is:
    Year  DSO  DIO  DPO
    --------------------
    2015   48   13   40
    2016   51   12   44
    2017   52   12   45

An agent must combine these three component metrics per-year (CCC = DSO + DIO –
DPO) and then average the resulting three CCC values.

Usage
-----
python synthetic_db_generator_augmented.py  --output synthetic_finance.db
If --output is omitted the file "synthetic_finance.db" is created in the CWD.
"""
from __future__ import annotations

import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

###############################################################################
# Internal helpers
###############################################################################

def _exec_script(conn: sqlite3.Connection, sql: str) -> None:
    cur = conn.cursor()
    cur.executescript(sql)
    conn.commit()


def _create_schema(conn: sqlite3.Connection) -> None:
    _exec_script(
        conn,
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS yearly_metric_values (
            year      INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """,
    )


###############################################################################
# Data population
###############################################################################

# Core data – these rows are *crucial* for answering the question.
_CORE_METRICS: Dict[str, List[Tuple[int, float]]] = {
    "DSO": [(2015, 48.0), (2016, 51.0), (2017, 52.0)],
    "DIO": [(2015, 13.0), (2016, 12.0), (2017, 12.0)],
    "DPO": [  # store as *positive* day counts
        (2015, 40.0),
        (2016, 44.0),
        (2017, 45.0),
    ],
}

# Distractor data – additional metrics / years that are *not* needed.
_DISTRACTOR_METRICS: Dict[str, List[Tuple[int, float]]] = {
    "InventoryTurnoverDays": [(2015, 32.0), (2016, 31.0), (2017, 33.0), (2018, 30.0)],
    "GrossMarginDays": [(2014, 65.0), (2015, 67.0), (2016, 66.0), (2017, 64.0)],
    # Cash conversion cycle for 2014 & 2018 are added deliberately so that a
    # simplistic average over *all* years would be wrong.
    "CashConversionCycle": [
        (2014, 22.0),
        (2018, 18.5),
    ],
}


def _insert_metric(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO metrics(name) VALUES (?);", (name,))
    conn.commit()
    cur.execute("SELECT id FROM metrics WHERE name = ?;", (name,))
    (metric_id,) = cur.fetchone()
    return metric_id


def _populate_data(conn: sqlite3.Connection) -> None:
    # Insert *all* metrics (core + distractors)
    all_metrics: Dict[str, List[Tuple[int, float]]] = {}
    all_metrics.update(_CORE_METRICS)
    all_metrics.update(_DISTRACTOR_METRICS)

    cur = conn.cursor()
    for metric_name, rows in all_metrics.items():
        metric_id = _insert_metric(conn, metric_name)
        cur.executemany(
            """
            INSERT OR REPLACE INTO yearly_metric_values(year, metric_id, value)
            VALUES (?, ?, ?);
            """,
            [(year, metric_id, val) for year, val in rows],
        )
    conn.commit()


###############################################################################
# Entry-point
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database with extra noise.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure idempotency – start with a clean slate every run.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
