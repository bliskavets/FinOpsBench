import argparse
import random
import sqlite3
from pathlib import Path

"""Synthetic DB *augmented* generator

We extend the very small schema from the initial variant into a more de-normalised
multi-table layout that intentionally increases indirection.  The core numbers
required to answer the target question are **still** present – merely hidden one
layer deeper so that the agent has to use several tools / hops.

Schema overview (all amounts are in *billions* of dollars):

metric            (metric_id  PK, category_id FK, metric_name TEXT)
metric_category   (category_id PK, category_name TEXT)
years             (year_id    PK, year_value  INTEGER UNIQUE)
metric_amounts    (metric_id  FK, year_id     FK, amount_bil REAL,
                   PRIMARY KEY (metric_id, year_id))

A couple of extra tables with *irrelevant* content – solely for distraction –
are created as well (e.g. `quarterly_summaries`).  The public tool set will not
leak full SQL access; instead only higher-level wrappers will be available.
"""

###############################################################################
# Helper utilities
###############################################################################


def _ensure_fresh(path: Path):
    if path.exists():
        path.unlink()


def _insert_bulk(cur, sql, rows):
    cur.executemany(sql, rows)


###############################################################################
# Main DB creator
###############################################################################


def create_augmented_db(db_path: Path):
    _ensure_fresh(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE metric_category (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL
        );

        CREATE TABLE metric (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER,
            metric_name TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES metric_category(category_id)
        );

        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_value INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE metric_amounts (
            metric_id  INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            amount_bil REAL    NOT NULL,
            PRIMARY KEY (metric_id, year_id),
            FOREIGN KEY (metric_id) REFERENCES metric(metric_id),
            FOREIGN KEY (year_id)   REFERENCES years(year_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate lookup tables
    # ------------------------------------------------------------------
    categories = [
        ("securitization",),
        ("liquidity",),
        ("capital",),
    ]
    _insert_bulk(cur, "INSERT INTO metric_category (category_name) VALUES (?)", categories)

    # Grab category ids for later use
    cur.execute("SELECT category_id, category_name FROM metric_category")
    cat_map = {row[1]: row[0] for row in cur.fetchall()}

    metrics = [
        # Core metric required for the answer
        (cat_map["securitization"], "proceeds from new securitizations"),
        # Some distractors
        (cat_map["securitization"], "proceeds from resecuritizations"),
        (cat_map["liquidity"], "cash flows received on retained interests and other net cash flows"),
        (cat_map["capital"], "tier-1 capital ratio"),
    ]
    _insert_bulk(cur, "INSERT INTO metric (category_id, metric_name) VALUES (?, ?)", metrics)

    # Map metric_name -> metric_id
    cur.execute("SELECT metric_id, metric_name FROM metric")
    metric_map = {row[1]: row[0] for row in cur.fetchall()}

    years = [(2006,), (2007,), (2008,), (2009,)]  # 2009 acts as noise
    _insert_bulk(cur, "INSERT INTO years (year_value) VALUES (?)", years)

    # Map year_value -> year_id
    cur.execute("SELECT year_id, year_value FROM years")
    year_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert the *true* amounts necessary for the answer
    # ------------------------------------------------------------------
    needed_amounts = [
        (metric_map["proceeds from new securitizations"], year_map[2008], 1.2),
        (metric_map["proceeds from new securitizations"], year_map[2007], 10.5),
    ]

    # ------------------------------------------------------------------
    # Distraction amounts – random but plausible numbers
    # ------------------------------------------------------------------
    random.seed(42)
    distraction_amounts = []
    for m_name in metric_map:
        for yr in [2006, 2007, 2008, 2009]:
            # Skip already inserted *needed* rows
            if (metric_map[m_name], year_map[yr]) in [
                (metric_map["proceeds from new securitizations"], year_map[2008]),
                (metric_map["proceeds from new securitizations"], year_map[2007]),
            ]:
                continue
            amount = round(random.uniform(0.1, 25.0), 2)
            distraction_amounts.append((metric_map[m_name], year_map[yr], amount))

    _insert_bulk(
        cur,
        "INSERT INTO metric_amounts (metric_id, year_id, amount_bil) VALUES (?, ?, ?)",
        needed_amounts + distraction_amounts,
    )

    # ------------------------------------------------------------------
    # Extra table (completely irrelevant to the final answer) – quarterly summaries
    # This is here purely to increase schema complexity.
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE quarterly_summaries (
            qs_id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            amount_bil REAL NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metric(metric_id)
        );
        """
    )
    # Populate with nonsense randoms
    dummy_rows = []
    for m_id in metric_map.values():
        for yr in [2007, 2008, 2009]:
            for q in [1, 2, 3, 4]:
                dummy_rows.append((m_id, yr, q, round(random.uniform(0.05, 6.0), 3)))
    _insert_bulk(
        cur,
        "INSERT INTO quarterly_summaries (metric_id, year, quarter, amount_bil) VALUES (?, ?, ?, ?)",
        dummy_rows,
    )

    conn.commit()
    conn.close()


###############################################################################
# Entry-point
###############################################################################


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to place the generated sqlite database",
    )
    args = parser.parse_args()

    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
