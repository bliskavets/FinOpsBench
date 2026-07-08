#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py

This *augmented* data-generation script produces a **richer and more
realistic** SQLite database than the minimal version created in
``synthetic_db_generator.py``.  The schema is intentionally split into
multiple related tables and contains a considerable amount of *distractor*
information so that an agent has to perform several hops (joins,
aggregations, filtering by year & event-type, …) to retrieve the figures
needed for the task.

Schema (v2)
-----------
1) table ``capex_categories``
       id           INTEGER  PRIMARY KEY AUTOINCREMENT
       name         TEXT     UNIQUE NOT NULL           -- e.g. "trucks and equipment"

2) table ``capex_events``   -- *one row per addition / sale of P&E*
       id           INTEGER  PRIMARY KEY AUTOINCREMENT
       category_id  INTEGER  NOT NULL  REFERENCES capex_categories(id)
       year         INTEGER  NOT NULL                -- fiscal year
       event_type   TEXT     NOT NULL  CHECK (event_type IN ('addition','sale','transfer','impairment'))
       amount       REAL     NOT NULL                -- positive USD millions (*always* recorded as +)
       note         TEXT

3) table ``yearly_net_capex``   -- *pre-calculated helper values (optional)*
       year         INTEGER  PRIMARY KEY
       net_amount   REAL     NOT NULL                -- additions − sales for that year

The crucial 2017 figures appear *only* indirectly:
   • four **addition** rows (trucks & equipment, landfill, containers, facilities) totalling +990
   • one **sale**      row  (generic proceeds)                                     +15
   • Corresponding net figure 975 is also stored in ``yearly_net_capex`` for convenience.

Extra years (2016 & 2018) and several irrelevant categories/events are
inserted to increase the search space and create plausible traps.
"""

import argparse
import os
import sqlite3
from collections import defaultdict
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def _create_schema(con: sqlite3.Connection):
    con.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS yearly_net_capex;
        DROP TABLE IF EXISTS capex_events;
        DROP TABLE IF EXISTS capex_categories;

        CREATE TABLE capex_categories (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE capex_events (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL REFERENCES capex_categories(id) ON DELETE CASCADE,
            year         INTEGER NOT NULL,
            event_type   TEXT NOT NULL CHECK (event_type IN ('addition','sale','transfer','impairment')),
            amount       REAL NOT NULL,
            note         TEXT
        );

        CREATE TABLE yearly_net_capex (
            year        INTEGER PRIMARY KEY,
            net_amount  REAL NOT NULL
        );
        """
    )
    con.commit()


def _insert_category(con: sqlite3.Connection, name: str) -> int:
    cur = con.execute("INSERT INTO capex_categories(name) VALUES (?)", (name,))
    return cur.lastrowid


def _populate_data(con: sqlite3.Connection):
    """Insert synthetic data for years 2016-2018.

    The *relevant* 2017 rows mirror the original markdown table.  Additional
    noise is added for realism.
    """

    # ------------------------------------------------------------------
    # 1) categories
    # ------------------------------------------------------------------
    category_names = [
        "trucks and equipment",
        "landfill",
        "containers",
        "facilities and other",
        # Distractors
        "office furniture",
        "computer hardware",
        "buildings",
    ]
    cat_ids: Dict[str, int] = {}
    for name in category_names:
        cat_ids[name] = _insert_category(con, name)

    # ------------------------------------------------------------------
    # 2) capex events (additions, sales, …)
    # ------------------------------------------------------------------
    events: List[Tuple[int, int, str, float, str]] = []  # (cat_id, year, type, amount, note)

    # --- 2017 (key year) ------------------------------------------------
    events += [
        (cat_ids["trucks and equipment"], 2017, "addition", 350.0, "budgeted fleet expansion"),
        (cat_ids["landfill"],               2017, "addition", 330.0, None),
        (cat_ids["containers"],             2017, "addition", 160.0, None),
        (cat_ids["facilities and other"],   2017, "addition", 150.0, None),
        # sale proceeds (recorded positive; will be *subtracted* when computing net)
        (cat_ids["trucks and equipment"],   2017, "sale",     7.0,  "retired vehicles"),
        (cat_ids["containers"],             2017, "sale",     8.0,  "scrapped containers"),
    ]

    # --- 2016 (noise) ---------------------------------------------------
    events += [
        (cat_ids["trucks and equipment"], 2016, "addition", 290.0, None),
        (cat_ids["landfill"],             2016, "addition", 305.0, None),
        (cat_ids["containers"],           2016, "addition", 120.0, None),
        (cat_ids["trucks and equipment"], 2016, "sale",      5.0,  None),
        (cat_ids["containers"],           2016, "impairment", 4.0,  None),
    ]

    # --- 2018 (noise) ---------------------------------------------------
    events += [
        (cat_ids["trucks and equipment"], 2018, "addition", 410.0, None),
        (cat_ids["landfill"],             2018, "addition", 350.0, None),
        (cat_ids["office furniture"],     2018, "addition", 25.0,  None),
        (cat_ids["buildings"],            2018, "addition", 60.0,  None),
        (cat_ids["trucks and equipment"], 2018, "sale",     10.0,  None),
    ]

    # Batch-insert
    con.executemany(
        """
        INSERT INTO capex_events (category_id, year, event_type, amount, note)
        VALUES (?,?,?,?,?)
        """,
        events,
    )

    # ------------------------------------------------------------------
    # 3) Pre-compute yearly *net* capex figures and store them ------------
    # ------------------------------------------------------------------
    additions: Dict[int, float] = defaultdict(float)
    sales: Dict[int, float] = defaultdict(float)

    for (_, year, event_type, amount, _) in events:
        if event_type == "addition":
            additions[year] += amount
        elif event_type == "sale":
            sales[year] += amount
        # other event types (transfer, impairment) intentionally ignored for net calc

    net_rows: List[Tuple[int, float]] = []
    for year in sorted({*additions.keys(), *sales.keys()}):
        net = additions.get(year, 0.0) - sales.get(year, 0.0)
        net_rows.append((year, net))

    con.executemany("INSERT INTO yearly_net_capex(year, net_amount) VALUES (?,?)", net_rows)
    con.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    _ensure_dir(args.output)
    con = sqlite3.connect(args.output)
    try:
        _create_schema(con)
        _populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
