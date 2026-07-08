import argparse
import sqlite3
import os
from random import randint, choice, seed

"""
Augmented Synthetic DB Generator
--------------------------------
This script builds a *richer* SQLite database than the minimal version used in
`synthetic_db_generator.py`.  The goal is to make the data model more realistic
and multi-table, so that an agent needs to navigate indirections to retrieve
simple figures.

Schema overview (only tables relevant to the correct answer are documented in
full – several decoy tables are created purely for additional complexity):

1. years
   ├─ year_id   INTEGER PRIMARY KEY
   └─ year      INTEGER UNIQUE NOT NULL

2. metrics
   ├─ metric_id INTEGER PRIMARY KEY
   └─ name      TEXT UNIQUE NOT NULL            -- e.g. "new_cases_filed"

3. asbestos_stats
   ├─ year_id   INTEGER NOT NULL               -- FK → years(year_id)
   ├─ metric_id INTEGER NOT NULL               -- FK → metrics(metric_id)
   └─ value     INTEGER NOT NULL
   PRIMARY KEY (year_id, metric_id)

4. asbestos_region_stats  (decoy – not needed for the answer)
5. litigation_costs       (decoy – not needed for the answer)
6. settlements            (decoy – not needed for the answer)

Only the combination of (years · metrics · asbestos_stats) is needed to compute
"percentage of new cases filed as part of total cases in 2010".  The decoy
relations make the environment noisier.
"""

def _exec(cur, sql, params=None):
    if params is None:
        cur.execute(sql)
    else:
        cur.execute(sql, params)

def create_database(db_path: str):
    # Ensure a clean slate every time we are invoked
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------- core tables --------------------
    _exec(cur, """
        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY,
            year     INTEGER UNIQUE NOT NULL
        );
    """)

    _exec(cur, """
        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY,
            name      TEXT UNIQUE NOT NULL
        );
    """)

    _exec(cur, """
        CREATE TABLE asbestos_stats (
            year_id   INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value     INTEGER NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES years(year_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
    """)

    # -------------------- decoy / noise tables --------------------
    _exec(cur, """
        CREATE TABLE asbestos_region_stats (
            region       TEXT,
            year_id      INTEGER,
            new_cases    INTEGER,
            resolved     INTEGER,
            outstanding  INTEGER,
            FOREIGN KEY (year_id) REFERENCES years(year_id)
        );
    """)

    _exec(cur, """
        CREATE TABLE litigation_costs (
            year_id  INTEGER,
            cost_mus REAL,                  -- cost in million USD
            description TEXT,
            FOREIGN KEY (year_id) REFERENCES years(year_id)
        );
    """)

    _exec(cur, """
        CREATE TABLE settlements (
            settlement_id INTEGER PRIMARY KEY,
            year_id       INTEGER,
            amount_mus    REAL,
            plaintiff_cnt INTEGER,
            status        TEXT,
            FOREIGN KEY (year_id) REFERENCES years(year_id)
        );
    """)

    # -------------------- seed reference data --------------------
    # years table – we populate 2007-2011 for extra noise
    years_to_insert = [2007, 2008, 2009, 2010, 2011]
    cur.executemany("INSERT INTO years(year) VALUES (?);", [(y,) for y in years_to_insert])

    # metrics table
    metric_names = [
        "new_cases_filed",
        "resolved_cases",
        "case_adjustments",
        "total_cases",
        "defense_costs",       # extra decoy metric
        "median_settlement"    # extra decoy metric
    ]
    cur.executemany("INSERT INTO metrics(name) VALUES (?);", [(m,) for m in metric_names])

    # Helper maps so we can refer to IDs easily
    cur.execute("SELECT year_id, year FROM years;")
    year_id_of = {year: year_id for year_id, year in cur.fetchall()}

    cur.execute("SELECT metric_id, name FROM metrics;")
    metric_id_of = {name: metric_id for metric_id, name in cur.fetchall()}

    # -------------------- true data for 2009 & 2010 (needed for the answer) --------------------
    asbestos_true_rows = [
        # (year, metric_name, value)
        (2009, "new_cases_filed", 0),        # not needed, but inserted for realism
        (2009, "total_cases", 526),
        (2010, "new_cases_filed", 41),
        (2010, "total_cases", 499),
        (2010, "resolved_cases", 70),        # decoy but plausible
        (2010, "case_adjustments", 2),
    ]

    cur.executemany(
        "INSERT INTO asbestos_stats(year_id, metric_id, value) VALUES (?,?,?);",
        [ (year_id_of[y], metric_id_of[m], v) for (y,m,v) in asbestos_true_rows ]
    )

    # -------------------- populate noise data --------------------
    seed(42)  # deterministic randomness

    # Random asbestos_region_stats entries (noise)
    regions = ["North", "South", "East", "West"]
    region_rows = []
    for y in years_to_insert:
        for r in regions:
            region_rows.append((r, year_id_of[y], randint(0, 100), randint(0, 100), randint(0, 500)))
    cur.executemany(
        "INSERT INTO asbestos_region_stats(region, year_id, new_cases, resolved, outstanding) VALUES (?,?,?,?,?);",
        region_rows
    )

    # Random litigation_costs (noise)
    litig_rows = []
    for y in years_to_insert:
        litig_rows.append((year_id_of[y], round(randint(1, 20) + randint(0, 99)/100, 2), f"Litigation activity {y}"))
    cur.executemany(
        "INSERT INTO litigation_costs(year_id, cost_mus, description) VALUES (?,?,?);",
        litig_rows
    )

    # Random settlements – further noise
    settlements_rows = []
    statuses = ["open", "closed", "appealed"]
    for sid in range(1, 31):
        yr = choice(years_to_insert)
        settlements_rows.append((sid, year_id_of[yr], round(randint(1,50) + randint(0,99)/100,2), randint(1,200), choice(statuses)))
    cur.executemany(
        "INSERT INTO settlements(settlement_id, year_id, amount_mus, plaintiff_cnt, status) VALUES (?,?,?,?,?);",
        settlements_rows
    )

    # Finalise
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic SQLite DB for financial question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file path")
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
