import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
Augmented synthetic database generator for the BlackRock financial scenario.
--------------------------------------------------------------------------
This script considerably extends the simple database produced in the
baseline environment.  The goal is to make the data model richer and the path
from raw data to the final answer longer (more hops).

Schema (ER-style description)
=============================
1. metrics           -- master list of metric names
   id   INTEGER  PK
   name TEXT     UNIQUE NOT NULL           e.g. "non_operating_income_expense_gaap"

2. fiscal_years      -- master list of fiscal years
   id   INTEGER  PK
   year INTEGER  UNIQUE NOT NULL           e.g. 2010

3. metric_values     -- fact table holding the actual values
   id           INTEGER PK
   metric_id    INTEGER NOT NULL          FK → metrics(id)
   fiscal_year  INTEGER NOT NULL          FK → fiscal_years(id)
   source       TEXT     NOT NULL         free-form label (e.g. "10K")
   value_mil    REAL     NOT NULL         signed, in millions USD

4. financial_notes   -- noisy supplementary information (for distraction)
   id           INTEGER PK
   metric_id    INTEGER
   note_text    TEXT

The *metric_values* table stores multiple sources per metric/year;  the tools
that the agent will use later will pick the *authoritative* source, but other
rows exist to mislead naïve approaches.

Only a subset of the rows are actually necessary for answering the task, but
many extra rows are generated to add realism / difficulty.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# Authoritative figures required to answer the question (in millions USD)
AUTHORITATIVE_VALUES: List[Tuple[int, str, float]] = [
    (2010, "non_operating_income_expense_gaap", 23),
    (2009, "non_operating_income_expense_gaap", -6),
    (2008, "non_operating_income_expense_gaap", -577),  # keep for consistency
]

# Additional metrics & years to create noise
EXTRA_METRICS = [
    "operating_income_gaap",
    "operating_income_adjusted",
    "total_revenue",
    "net_income_gaap",
]
EXTRA_YEARS = [2006, 2007, 2011, 2012]

# Possible (noisy) data sources for each metric/year
SOURCES = ["10K", "InvestorDeck", "PressRelease", "AnalystModel"]


def _ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS financial_notes;
        DROP TABLE IF EXISTS metric_values;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS metrics;

        CREATE TABLE metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE fiscal_years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE metric_values (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id    INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            source       TEXT NOT NULL,
            value_mil    REAL NOT NULL,
            FOREIGN KEY(metric_id)   REFERENCES metrics(id),
            FOREIGN KEY(fiscal_year) REFERENCES fiscal_years(id)
        );

        CREATE TABLE financial_notes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER,
            note_text TEXT,
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );
        """
    )


def _insert_master_tables(cur: sqlite3.Cursor):
    # Unique list of metric names (authoritative + extra)
    metric_names = sorted({m for _, m, _ in AUTHORITATIVE_VALUES}.union(EXTRA_METRICS))
    cur.executemany("INSERT INTO metrics (name) VALUES (?)", [(m,) for m in metric_names])

    # Unique list of fiscal years (authoritative + extra)
    years = sorted({y for y, _, _ in AUTHORITATIVE_VALUES}.union(EXTRA_YEARS))
    cur.executemany("INSERT INTO fiscal_years (year) VALUES (?)", [(y,) for y in years])


def _metric_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM metrics WHERE name = ?", (name,))
    row = cur.fetchone()
    return int(row[0])


def _year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (year,))
    row = cur.fetchone()
    return int(row[0])


def _insert_authoritative(cur: sqlite3.Cursor):
    rows = []
    for year, metric, value in AUTHORITATIVE_VALUES:
        rows.append(
            (
                _metric_id(cur, metric),
                _year_id(cur, year),
                "10K",  # authoritative source label
                float(value),
            )
        )
    cur.executemany(
        """
        INSERT INTO metric_values (metric_id, fiscal_year, source, value_mil)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )


def _insert_noise(cur: sqlite3.Cursor):
    random.seed(42)
    # Generate decoy rows for every metric/year/source combo EXCEPT those already inserted.
    cur.execute("SELECT id, name FROM metrics")
    metrics_all = cur.fetchall()  # list of (id, name)
    cur.execute("SELECT id, year FROM fiscal_years")
    years_all = cur.fetchall()  # list of (id, year)

    # Build a set of (metric_id, year_id) that already have authoritative data
    cur.execute("SELECT metric_id, fiscal_year FROM metric_values")
    auth_pairs = {(mid, yid) for mid, yid in cur.fetchall()}

    rows_noise = []
    for mid, mname in metrics_all:
        for yid, yval in years_all:
            if (mid, yid) in auth_pairs:
                # Insert at least one *additional* conflicting source for the same metric/year
                noisy_val = float(random.randint(-800, 800))
                rows_noise.append((mid, yid, "PressRelease", noisy_val))
            else:
                # Completely irrelevant metric/year combos
                noisy_val = float(random.randint(-1000, 1500))
                rows_noise.append((mid, yid, random.choice(SOURCES), noisy_val))

    cur.executemany(
        "INSERT INTO metric_values (metric_id, fiscal_year, source, value_mil) VALUES (?, ?, ?, ?)",
        rows_noise,
    )

    # Insert some random financial notes to create extra distraction
    sample_notes = [
        "Management believes adjusted metrics improve comparability across periods.",
        "Figures exclude BGI integration costs and restructuring charges.",
        "Certain values are net of non-controlling interest (NCI).",
        "Data sourced from preliminary filings and may differ from final 10K.",
    ]
    note_rows = []
    for mid, _ in metrics_all:
        note_rows.append((mid, random.choice(sample_notes)))
    cur.executemany("INSERT INTO financial_notes (metric_id, note_text) VALUES (?, ?)", note_rows)


def build_augmented_database(db_path: str = DEFAULT_DB_PATH):
    _ensure_dir(db_path)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        _insert_master_tables(cur)
        _insert_authoritative(cur)
        _insert_noise(cur)
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the augmented SQLite DB will be created.",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)
    print(f"Augmented synthetic finance database generated at {args.output}")


if __name__ == "__main__":
    main()
