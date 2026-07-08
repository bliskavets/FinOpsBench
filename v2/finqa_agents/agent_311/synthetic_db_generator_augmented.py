import argparse
import sqlite3
from pathlib import Path
import random

"""
Augmented Synthetic DB generator
--------------------------------
Generates a richer, more realistic SQLite database than the initial version.
The schema is intentionally normalised into multiple tables so that answering
one question may require several joins (years –> metric_values –> metrics etc.).

Main schema (star-like):

1. years               (id, year)
2. segments            (id, segment_name)             -- e.g. 'Consolidated', 'Utility', etc.
3. metric_categories   (id, name)                     -- e.g. 'Liquidity', 'Leverage'
4. metrics             (id, category_id, metric_code, metric_name)
5. metric_values       (id, metric_id, year_id, segment_id, value_percent)

Only a small subset of rows is actually relevant to the target question
("cash_to_debt_ratio" – consolidated – years 2005 and 2006). The rest exists
purely to distract and to force more hop reasoning.
"""


def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS metric_values;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS metric_categories;
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS years;

        CREATE TABLE years (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE segments (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name  TEXT NOT NULL UNIQUE
        );

        CREATE TABLE metric_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            metric_code   TEXT NOT NULL UNIQUE,  -- machine-friendly key
            metric_name   TEXT NOT NULL,        -- human-readable
            FOREIGN KEY (category_id) REFERENCES metric_categories(id)
        );

        CREATE TABLE metric_values (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id     INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            segment_id    INTEGER NOT NULL,
            value_percent REAL NOT NULL,
            FOREIGN KEY (metric_id)  REFERENCES metrics(id),
            FOREIGN KEY (year_id)    REFERENCES years(id),
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )
    conn.commit()


def seed_dimensions(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Years 2004-2009 for extra noise
    years = [(y,) for y in range(2004, 2010)]
    cur.executemany("INSERT INTO years (year) VALUES (?)", years)

    # Segments – include extra segments that are not needed for the answer
    segments = [
        ("Consolidated",),
        ("Utility",),
        ("NonUtility",),
        ("International",),
    ]
    cur.executemany("INSERT INTO segments (segment_name) VALUES (?)", segments)

    # Metric categories
    categories = [("Liquidity",), ("Leverage",), ("Profitability",), ("Efficiency",)]
    cur.executemany("INSERT INTO metric_categories (name) VALUES (?)", categories)

    conn.commit()


def id_lookup(cur: sqlite3.Cursor, table: str, col: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {col} = ?", (value,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Value '{value}' not found in {table}.{col}")
    return res[0]


def seed_metrics(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper to get category IDs
    get_cat = lambda name: id_lookup(cur, "metric_categories", "name", name)

    metric_rows = [
        (get_cat("Liquidity"), "cash_to_debt_ratio", "Cash-to-Debt Ratio (%)"),
        (get_cat("Leverage"), "debt_to_capital", "Debt-to-Capital (%)"),
        (get_cat("Liquidity"), "current_ratio", "Current Ratio (%)"),
        (get_cat("Liquidity"), "quick_ratio", "Quick Ratio (%)"),
        (get_cat("Profitability"), "return_on_equity", "Return on Equity (%)"),
    ]
    cur.executemany(
        "INSERT INTO metrics (category_id, metric_code, metric_name) VALUES (?,?,?)",
        metric_rows,
    )
    conn.commit()


def seed_metric_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helpers
    def gid(table, col, value):
        return id_lookup(cur, table, col, value)

    # Pre-calculated truthful data for the target question (cash-to-debt ratio, Consolidated, 2005 & 2006)
    cash_to_debt_metric_id = gid("metrics", "metric_code", "cash_to_debt_ratio")
    seg_consolidated_id = gid("segments", "segment_name", "Consolidated")
    year_2005_id = gid("years", "year", 2005)
    year_2006_id = gid("years", "year", 2006)
    year_2007_id = gid("years", "year", 2007)

    important_rows = [
        (cash_to_debt_metric_id, year_2005_id, seg_consolidated_id, 1.6),
        (cash_to_debt_metric_id, year_2006_id, seg_consolidated_id, 2.9),
        (cash_to_debt_metric_id, year_2007_id, seg_consolidated_id, 3.0),  # still useful noise
    ]

    # Generate lots of irrelevant rows for distraction
    random.seed(42)
    all_metric_ids = [r[0] for r in cur.execute("SELECT id FROM metrics").fetchall()]
    all_year_ids = [r[0] for r in cur.execute("SELECT id FROM years").fetchall()]
    all_segment_ids = [r[0] for r in cur.execute("SELECT id FROM segments").fetchall()]

    noise_rows = []
    for metric_id in all_metric_ids:
        for year_id in all_year_ids:
            for segment_id in all_segment_ids:
                # Skip rows we have already set explicitly for the important metric/segment/years
                if (metric_id, year_id, segment_id) in [row[:3] for row in important_rows]:
                    continue
                # Generate a semi-plausible random percentage between 0 and 100
                val = round(random.uniform(0, 80), 1)
                noise_rows.append((metric_id, year_id, segment_id, val))

    # Insert both important and noise rows
    cur.executemany(
        "INSERT INTO metric_values (metric_id, year_id, segment_id, value_percent) VALUES (?,?,?,?)",
        important_rows + noise_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created",
    )
    args = parser.parse_args()

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        init_schema(conn)
        seed_dimensions(conn)
        seed_metrics(conn)
        seed_metric_values(conn)
        print(f"Augmented synthetic financial database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
