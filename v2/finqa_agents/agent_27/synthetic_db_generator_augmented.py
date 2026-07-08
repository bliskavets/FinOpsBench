import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator significantly expands the
schema compared to the minimal variant used in the non-augmented environment.
The goals are:

1.  Increase schema complexity (more tables, foreign keys, additional columns)
    so that the reasoning path becomes longer / less obvious for an agent.
2.  Populate the database with **distractor data** – i.e. many more metrics and
    years than are actually required – in order to create potential traps.
3.  Keep the **true facts** that are necessary to answer the evaluation
    question intact and accessible through the more elaborate schema.

LAYOUT (ER-style overview)
==========================

    years               metrics                metric_values
    -----               -------                -------------
    year_id  PK         metric_id  PK          id           PK
    year                 name  UNIQUE         metric_id   FK -> metrics
                                             year_id     FK -> years
                                             unit
                                             value

    segments            segment_metric_values
    --------            ---------------------
    segment_id PK       id           PK
    name  UNIQUE        segment_id   FK -> segments
                       metric_id    FK -> metrics
                       year_id      FK -> years
                       unit
                       value

The primary *correct* facts we must encode are the **operating profit margins
(as adjusted)** for 2015 (13.0) and 2016 (14.6).  Everything else is noise.
"""

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
DB_FILENAME = "synthetic_finance.db"
RANDOM_SEED = 42  # ensures deterministic fake numbers across runs

# Metrics we are going to insert.  The first one is the only one that matters
# for solving the task – the others are decoys.
METRIC_NAMES = [
    "operating_profit_margin_adj",  # <-- TRUE signal
    "operating_profit_margin_rep",  # decoy
    "gross_profit_margin",          # decoy
    "revenue",                      # decoy
    "operating_expense_ratio",      # decoy
]

SEGMENT_NAMES = [
    "North America",
    "International",
    "Cabinets",
    "Plumbing",
]

YEAR_RANGE = list(range(2010, 2021))  # 2010-2020 inclusive

# Ground-truth values for the key metric
GROUND_TRUTH = {
    2015: 13.0,
    2016: 14.6,
    2017: 15.3,
}

# ---------------------------------------------------------------------------
# DB CREATION UTILITIES
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            unit TEXT NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id),
            FOREIGN KEY(year_id)   REFERENCES years(year_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_metric_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            unit TEXT NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY(metric_id)  REFERENCES metrics(metric_id),
            FOREIGN KEY(year_id)    REFERENCES years(year_id)
        )
        """
    )

    conn.commit()


def insert_base_reference_data(conn: sqlite3.Connection):
    """Populate `years`, `metrics` and `segments` lookup tables."""
    cur = conn.cursor()

    # years
    cur.executemany("INSERT OR IGNORE INTO years (year) VALUES (?)",
                    [(yr,) for yr in YEAR_RANGE])

    # metrics
    cur.executemany("INSERT OR IGNORE INTO metrics (name) VALUES (?)",
                    [(m,) for m in METRIC_NAMES])

    # segments
    cur.executemany("INSERT OR IGNORE INTO segments (name) VALUES (?)",
                    [(s,) for s in SEGMENT_NAMES])

    conn.commit()


def _lookup_id(cur: sqlite3.Cursor, table: str, column: str, value) -> int:
    cur.execute(f"SELECT {table[:-1]}_id FROM {table} WHERE {column} = ?", (value,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Value '{value}' not found in table '{table}'.")
    return int(res[0])


def insert_metric_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Build helper caches so we don't repeatedly query for ids
    year_id_map = {yr: _lookup_id(cur, "years", "year", yr) for yr in YEAR_RANGE}
    metric_id_map = {nm: _lookup_id(cur, "metrics", "name", nm) for nm in METRIC_NAMES}

    # 1️⃣  Insert *true* values for operating_profit_margin_adj
    rows: List[Tuple[int, int, str, float]] = []
    for yr, val in GROUND_TRUTH.items():
        rows.append((metric_id_map["operating_profit_margin_adj"], year_id_map[yr], "%", val))

    # 2️⃣  Insert *fake* distractor values for the same metric in other years
    random.seed(RANDOM_SEED)
    for yr in YEAR_RANGE:
        if yr in GROUND_TRUTH:
            continue  # already inserted
        fake_val = round(random.uniform(10.0, 20.0), 1)
        rows.append((metric_id_map["operating_profit_margin_adj"], year_id_map[yr], "%", fake_val))

    # 3️⃣  Insert values for the other (irrelevant) metrics across all years
    for metric_name in METRIC_NAMES[1:]:  # skip the first – it's already handled
        for yr in YEAR_RANGE:
            fake_val = round(random.uniform(5.0, 30.0), 1)
            unit = "%" if "margin" in metric_name or "ratio" in metric_name else "USDm"
            rows.append((metric_id_map[metric_name], year_id_map[yr], unit, fake_val))

    # Bulk insert into metric_values
    cur.executemany(
        """
        INSERT INTO metric_values (metric_id, year_id, unit, value)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# SEGMENT-LEVEL DATA (pure noise; not needed for the answer)
# ---------------------------------------------------------------------------


def insert_segment_level_noise(conn: sqlite3.Connection):
    """Populate the *segment_metric_values* table with random numbers.  None of
    these are required to obtain the answer but they exist to mislead naïve
    agents that over-explore the schema.
    """
    cur = conn.cursor()

    # Fetch mappings
    cur.execute("SELECT segment_id, name FROM segments")
    segments = cur.fetchall()
    cur.execute("SELECT metric_id, name FROM metrics")
    metrics = cur.fetchall()
    cur.execute("SELECT year_id, year FROM years")
    years = cur.fetchall()

    rows = []
    random.seed(RANDOM_SEED * 2)  # different seed for segment noise
    for seg_id, _ in segments:
        for metric_id, _ in metrics:
            for year_id, _ in years:
                val = round(random.uniform(0.0, 100.0), 2)
                unit = "%"  # keep simple
                rows.append((seg_id, metric_id, year_id, unit, val))

    cur.executemany(
        """
        INSERT INTO segment_metric_values (segment_id, metric_id, year_id, unit, value)
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# MAIN ENTRY POINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default=DB_FILENAME,
        help="Path where the augmented SQLite database should be created.",
    )
    args = parser.parse_args()

    # Ensure idempotency – delete existing file first.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    # Build the schema and load data
    create_schema(conn)
    insert_base_reference_data(conn)
    insert_metric_values(conn)
    insert_segment_level_noise(conn)

    conn.close()
    print(f"Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
