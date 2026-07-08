import sqlite3
import argparse
import os
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* sqlite database than the one produced by the
minimal generator.  The information required to answer the core question
(labour-related deemed claim amount vs. total reorganisation items in 2013)
remains present but is now split across several tables and surrounded by
additional years and distracting financial information so that the retrieval
path is longer and noisier.

Schema (high-level)
-------------------
1. categories
      category_id     INTEGER  PK
      name            TEXT     UNIQUE

2. reorg_entries  – each row is a *component* of a reorganisation category for
   a given year (the sum of all components within a category/year equals the
   category total).
      entry_id        INTEGER  PK
      category_id     INTEGER  FK → categories(category_id)
      year            INTEGER
      component       TEXT
      amount_millions REAL

3. reorg_totals – stores the *grand total* of reorganisation items for a year.
      year            INTEGER  PK
      total_millions  REAL

4. interest_expense – completely irrelevant to the question, added as noise.
      year            INTEGER  PK
      net_expense_millions REAL

5. fx_rates – foreign-exchange rates (noise).
      year            INTEGER
      currency        TEXT
      avg_rate        REAL
      PRIMARY KEY (year, currency)

Only tables (1)–(3) are actually needed to answer the question, but
surrounding noise makes the environment more realistic and adversarial.
"""

# ---------------------------------------------------------------------------
# Helper data
# ---------------------------------------------------------------------------

CATEGORY_NAMES: List[str] = [
    "labor-related deemed claim",
    "aircraft and facility financing renegotiations and rejections",
    "fair value of conversion discount",
    "professional fees",
    "other",
]

# Components that sum to the category figure for 2013
COMPONENT_BREAKDOWN_2013: Dict[str, List[Tuple[str, float]]] = {
    "labor-related deemed claim": [
        ("pilot group", 800.0),
        ("flight attendants group", 300.0),
        ("mechanics & ramp", 633.0),
    ],
    "aircraft and facility financing renegotiations and rejections": [
        ("aircraft financing", 200.0),
        ("facility financing", 125.0),
    ],
    "fair value of conversion discount": [
        ("conversion discount (single component)", 218.0),
    ],
    "professional fees": [
        ("legal services", 120.0),
        ("advisory & consulting", 79.0),
    ],
    "other": [
        ("misc. reorganisation charges", 180.0),
    ],
}

CATEGORY_TOTALS_2013: Dict[str, float] = {
    cat: sum(amt for _comp, amt in comps)
    for cat, comps in COMPONENT_BREAKDOWN_2013.items()
}

TOTAL_REORG_2013 = sum(CATEGORY_TOTALS_2013.values())  # 2655.0

# For extra years (noise) – completely fabricated figures
CATEGORY_TOTALS_2012 = {
    "labor-related deemed claim": 1500.0,
    "aircraft and facility financing renegotiations and rejections": 410.0,
    "fair value of conversion discount": 190.0,
    "professional fees": 210.0,
    "other": 160.0,
}
TOTAL_REORG_2012 = sum(CATEGORY_TOTALS_2012.values())  # 2470.0

CATEGORY_TOTALS_2014 = {
    "labor-related deemed claim": 0.0,  # not applicable post-emergence
    "aircraft and facility financing renegotiations and rejections": 50.0,
    "fair value of conversion discount": 0.0,
    "professional fees": 95.0,
    "other": 70.0,
}
TOTAL_REORG_2014 = sum(CATEGORY_TOTALS_2014.values())  # 215.0

# Noise tables
INTEREST_EXPENSE = {2012: 1450.0, 2013: 1201.0, 2014: 952.0}
FX_RATES = [
    (2012, "VEF", 4.3),
    (2013, "VEF", 6.3),
    (2014, "VEF", 10.8),
    (2012, "BRL", 2.0),
    (2013, "BRL", 2.35),
    (2014, "BRL", 2.75),
]

# ---------------------------------------------------------------------------
# DB creation logic
# ---------------------------------------------------------------------------

def create_db(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop existing tables to keep the script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS fx_rates;
        DROP TABLE IF EXISTS interest_expense;
        DROP TABLE IF EXISTS reorg_entries;
        DROP TABLE IF EXISTS reorg_totals;
        DROP TABLE IF EXISTS categories;
        """
    )

    # ------------------------------------------------------------------
    # Create schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE reorg_entries (
            entry_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            component       TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );

        CREATE TABLE reorg_totals (
            year             INTEGER PRIMARY KEY,
            total_millions   REAL NOT NULL
        );

        -- Noise tables
        CREATE TABLE interest_expense (
            year                   INTEGER PRIMARY KEY,
            net_expense_millions   REAL NOT NULL
        );

        CREATE TABLE fx_rates (
            year       INTEGER NOT NULL,
            currency   TEXT NOT NULL,
            avg_rate   REAL NOT NULL,
            PRIMARY KEY (year, currency)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate categories
    # ------------------------------------------------------------------
    cur.executemany("INSERT INTO categories (name) VALUES (?)", [(n,) for n in CATEGORY_NAMES])

    # Helper to fetch category_id quickly
    cur.execute("SELECT category_id, name FROM categories")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert reorg_entries data for 2013 with component breakdown
    # ------------------------------------------------------------------
    rows: List[Tuple[int, int, str, float]] = []

    for cat_name, components in COMPONENT_BREAKDOWN_2013.items():
        cid = cat_id_map[cat_name]
        for comp_name, amt in components:
            rows.append((cid, 2013, comp_name, amt))

    # Extra noise years – insert as *single component* rows so that they
    # superficially resemble the 2013 data but are irrelevant to the answer.
    for cat_name, amt in CATEGORY_TOTALS_2012.items():
        cid = cat_id_map[cat_name]
        rows.append((cid, 2012, "aggregate component", amt))

    for cat_name, amt in CATEGORY_TOTALS_2014.items():
        cid = cat_id_map[cat_name]
        rows.append((cid, 2014, "aggregate component", amt))

    cur.executemany(
        "INSERT INTO reorg_entries (category_id, year, component, amount_millions) VALUES (?,?,?,?)",
        rows,
    )

    # ------------------------------------------------------------------
    # Insert totals per year
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO reorg_totals (year, total_millions) VALUES (?,?)",
        [
            (2012, TOTAL_REORG_2012),
            (2013, TOTAL_REORG_2013),
            (2014, TOTAL_REORG_2014),
        ],
    )

    # ------------------------------------------------------------------
    # Populate noise tables
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO interest_expense (year, net_expense_millions) VALUES (?,?)",
        [(y, v) for y, v in INTEREST_EXPENSE.items()],
    )

    cur.executemany(
        "INSERT INTO fx_rates (year, currency, avg_rate) VALUES (?,?,?)",
        FX_RATES,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite DB will be stored"
    )
    args = parser.parse_args()

    create_db(args.output)
