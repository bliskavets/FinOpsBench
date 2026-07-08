import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script creates a *richer* fictitious finance-domain SQLite database that
still contains the information required to answer the sample question but now
stores it in a more relational, multi-table form surrounded by extra (mostly
irrelevant) data.

Schema
======
1. years
   • year_id  INTEGER  PRIMARY KEY
   • year     INTEGER  UNIQUE NOT NULL

2. segments
   • segment_id  INTEGER PRIMARY KEY
   • name        TEXT    UNIQUE NOT NULL

3. metrics
   • metric_id  INTEGER PRIMARY KEY
   • name       TEXT    UNIQUE NOT NULL

4. financial_values
   • id          INTEGER PRIMARY KEY AUTOINCREMENT
   • segment_id  INTEGER  NOT NULL  REFERENCES segments(segment_id)
   • metric_id   INTEGER  NOT NULL  REFERENCES metrics(metric_id)
   • year_id     INTEGER  NOT NULL  REFERENCES years(year_id)
   • amount      REAL     NOT NULL

Rationale for Complexity
------------------------
•  The single table used in the basic environment has been decomposed into
   four tables (star schema style).  Retrieving “net sales for 2013” now
   requires three separate look-ups (year→id, metric→id, segment→id) followed
   by a join.
•  Multiple business segments ("Aeronautics", "IS&GS", "Space", etc.) and
   several metrics are inserted so that the agent can easily get distracted by
   irrelevant rows.
•  Additional *noise years* (2010, 2011, 2015) are stored to expand the search
   space even further.
•  Random numbers are used for *all* rows **except** the key triple
   (segment = "IS&GS", metric = "net_sales", years 2012-2014) which carry the
   authoritative values taken from the scenario description.
"""

# ---------------------------------------------------------------------------
# DATA THAT MATTERS FOR THE TASK (kept identical to the scenario)
# ---------------------------------------------------------------------------
ISGS_NET_SALES: List[Tuple[int, float]] = [
    (2012, 8846.0),
    (2013, 8367.0),
    (2014, 7788.0),
]

# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def random_money(low: int = 5000, high: int = 15000) -> float:
    """Return a random float representing millions of USD."""
    return float(random.randint(low, high))


def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY,
            year     INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE segments (
            segment_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financial_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY(metric_id)  REFERENCES metrics(metric_id),
            FOREIGN KEY(year_id)    REFERENCES years(year_id)
        );
        """
    )


def populate_reference_tables(cur: sqlite3.Cursor):
    # Years table (add a few extra noise years to increase complexity)
    years = [2010, 2011, 2012, 2013, 2014, 2015]
    cur.executemany("INSERT INTO years(year) VALUES (?)", [(y,) for y in years])

    # Segments
    segments = [
        "Aeronautics",
        "IS&GS",           # Information Systems & Global Solutions  (IMPORTANT)
        "Space",
        "Missiles & Fire Control",
        "Rotary & Mission Systems",
    ]
    cur.executemany("INSERT INTO segments(name) VALUES (?)", [(s,) for s in segments])

    # Metrics
    metrics = [
        "net_sales",          # IMPORTANT
        "operating_profit",
        "operating_margins",
        "backlog",
        "r_and_d_expense",
        "free_cash_flow",
    ]
    cur.executemany("INSERT INTO metrics(name) VALUES (?)", [(m,) for m in metrics])


def get_id(cur: sqlite3.Cursor, table: str, key_field: str, value):
    cur.execute(f"SELECT {table[:-1]}_id FROM {table} WHERE {key_field} = ?", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value '{value}' not found in table '{table}'.")
    return row[0]


def populate_financial_values(cur: sqlite3.Cursor):
    """Insert both the task-relevant rows and a large number of distractors."""

    # Cache ID look-ups for speed/readability
    seg_id_isgs = get_id(cur, "segments", "name", "IS&GS")
    metric_id_net_sales = get_id(cur, "metrics", "name", "net_sales")

    # Insert the *true* IS&GS net-sales numbers for 2012-2014
    for year, amount in ISGS_NET_SALES:
        year_id = get_id(cur, "years", "year", year)
        cur.execute(
            "INSERT INTO financial_values(segment_id, metric_id, year_id, amount) VALUES (?, ?, ?, ?)",
            (seg_id_isgs, metric_id_net_sales, year_id, amount),
        )

    # ------------------------------------------------------------------
    # Insert a bunch of noise rows for other segments/metrics/years
    # ------------------------------------------------------------------
    cur.execute("SELECT segment_id FROM segments WHERE name != 'IS&GS'")
    other_segments = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT metric_id FROM metrics")
    all_metrics = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT year_id FROM years")
    all_year_ids = [row[0] for row in cur.fetchall()]

    # Generate ~ 300 random rows of irrelevant data
    rows_to_insert: List[Tuple[int, int, int, float]] = []
    for _ in range(300):
        seg = random.choice(other_segments)
        met = random.choice(all_metrics)
        yr = random.choice(all_year_ids)
        amt = random_money()
        rows_to_insert.append((seg, met, yr, amt))

    # Also add irrelevant metrics for IS&GS to create subtler traps
    metric_ids_except_net_sales = [mid for mid in all_metrics if mid != metric_id_net_sales]
    seg_id_isgs_list = [seg_id_isgs]
    for seg in seg_id_isgs_list:
        for met in metric_ids_except_net_sales:
            for yr in all_year_ids:
                # Skip if we already inserted the real ones (net_sales for 2012-2014)
                amt = random_money()
                rows_to_insert.append((seg, met, yr, amt))

    cur.executemany(
        "INSERT INTO financial_values(segment_id, metric_id, year_id, amount) VALUES (?, ?, ?, ?)",
        rows_to_insert,
    )


# ---------------------------------------------------------------------------
# MAIN ENTRY POINT
# ---------------------------------------------------------------------------

def create_augmented_db(path: str):
    """Create the augmented SQLite database at *path* (overwrite if exists)."""
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_schema(cur)
    populate_reference_tables(cur)
    populate_financial_values(cur)

    # Helpful indices for later tool performance
    cur.executescript(
        """
        CREATE INDEX idx_fin_values_lookup ON financial_values(segment_id, metric_id, year_id);
        """
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    random.seed(87)  # deterministic noise
    create_augmented_db(args.output)
    print(f"Augmented database created at '{args.output}'.")


if __name__ == "__main__":
    main()
