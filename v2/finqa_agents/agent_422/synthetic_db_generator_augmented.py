import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database than the minimal version in
`synthetic_db_generator.py`.  The objective is to keep the information that
is strictly necessary to answer the question (the weighted-average exercise
prices for *exercisable* stock-option awards in 2005 and 2006) while embedding
that information in a more elaborate schema that also contains additional
(but irrelevant) facts intended to act as distractors.

Schema overview
===============
1. years
   • year_id INTEGER PRIMARY KEY  – surrogate key
   • calendar_year INTEGER UNIQUE – e.g. 2005, 2006 …

2. option_metrics
   • metric_id INTEGER PRIMARY KEY
   • year_id   INTEGER     – FK → years(year_id)
   • option_type TEXT      – 'exercisable', 'outstanding', 'granted', …
   • metric_name TEXT      – e.g. 'shares', 'weighted_avg_price', 'intrinsic_value'
   • metric_value REAL

Placing every data point in an EAV (Entity/Attribute/Value) table forces the
agent to query multiple rows to collect the two numeric values of interest.

The database is still deterministic – we only randomise *non-essential* rows
so that they cannot be exploited for shortcuts yet keep the dataset looking
realistic.
"""

###############################################################################
# Data used for the correct answer                                            #
###############################################################################

ESSENTIAL_DATA = [
    # year, option_type, metric_name, metric_value
    (2005, "exercisable", "shares",            13_582_000),
    (2005, "exercisable", "weighted_avg_price", 56.58),

    (2006, "exercisable", "shares",            10_743_000),
    (2006, "exercisable", "weighted_avg_price", 58.38),
]

###############################################################################
# Helper functions                                                            #
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS years (
            year_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS option_metrics (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id      INTEGER NOT NULL REFERENCES years(year_id) ON DELETE CASCADE,
            option_type  TEXT    NOT NULL,      -- exercisable / outstanding / granted / etc.
            metric_name  TEXT    NOT NULL,      -- shares / weighted_avg_price / intrinsic_value / ...
            metric_value REAL    NOT NULL
        );
        """
    )
    conn.commit()


def _get_or_create_year_id(conn: sqlite3.Connection, calendar_year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT year_id FROM years WHERE calendar_year = ?;", (calendar_year,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO years (calendar_year) VALUES (?);", (calendar_year,))
    conn.commit()
    return cur.lastrowid


def insert_metric(conn: sqlite3.Connection, year: int, option_type: str, metric_name: str, value: float):
    year_id = _get_or_create_year_id(conn, year)
    conn.execute(
        """INSERT INTO option_metrics (year_id, option_type, metric_name, metric_value)
               VALUES (?, ?, ?, ?);""",
        (year_id, option_type, metric_name, value),
    )


def populate_essential_data(conn: sqlite3.Connection):
    for year, opt_type, mname, mval in ESSENTIAL_DATA:
        insert_metric(conn, year, opt_type, mname, mval)
    conn.commit()

###############################################################################
# Distractor / filler data                                                    #
###############################################################################

RANDOM_YEARS = [2004, 2007, 2008, 2009, 2010]
OPTION_TYPES = ["exercisable", "outstanding", "granted"]
METRICS = {
    "shares": lambda: random.randint(5_000_000, 20_000_000),
    "weighted_avg_price": lambda: round(random.uniform(45, 75), 2),
    "intrinsic_value": lambda: round(random.uniform(10, 150), 2),
}


def populate_distractor_data(conn: sqlite3.Connection, seed: int = 42):
    random.seed(seed)
    for yr in RANDOM_YEARS:
        for opt_type in OPTION_TYPES:
            for metric_name, rnd_fn in METRICS.items():
                # To avoid duplicating essential rows, skip the exact keys that are essential.
                if (yr, opt_type, metric_name) in { (y, t, m) for y, t, m, _ in ESSENTIAL_DATA}:  # noqa: E501
                    continue
                insert_metric(conn, yr, opt_type, metric_name, rnd_fn())
    conn.commit()

###############################################################################
# Entry point                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite database path")
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        populate_essential_data(conn)
        populate_distractor_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()