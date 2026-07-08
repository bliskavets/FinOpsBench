import argparse
import os
import sqlite3
from typing import Dict, Tuple

# ------------- Helper functions ------------------------------------------------

def _create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop tables if they already exist – this makes the script idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS quarterly_segment_revenues;
        DROP TABLE IF EXISTS segment_total_revenues;
        DROP TABLE IF EXISTS segment_revenues;
        DROP TABLE IF EXISTS revenue_categories;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS segments;
        """
    )

    # Core dimension tables
    cur.execute(
        """
        CREATE TABLE segments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE years (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE revenue_categories (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name   TEXT UNIQUE NOT NULL
        )
        """
    )

    # Fact tables (annual granularity)
    cur.execute(
        """
        CREATE TABLE segment_revenues (
            segment_id      INTEGER NOT NULL,
            year_id         INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            revenue_millions REAL NOT NULL,
            PRIMARY KEY (segment_id, year_id, category_id),
            FOREIGN KEY (segment_id)  REFERENCES segments(id),
            FOREIGN KEY (year_id)     REFERENCES years(id),
            FOREIGN KEY (category_id) REFERENCES revenue_categories(id)
        )
        """
    )

    # Totals table (helps keep a quick reference, but agent could also recompute)
    cur.execute(
        """
        CREATE TABLE segment_total_revenues (
            segment_id      INTEGER NOT NULL,
            year_id         INTEGER NOT NULL,
            total_revenue_millions REAL NOT NULL,
            PRIMARY KEY (segment_id, year_id),
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (year_id)    REFERENCES years(id)
        )
        """
    )

    # Noise table – quarterly breakdown the agent does not actually need
    cur.execute(
        """
        CREATE TABLE quarterly_segment_revenues (
            segment_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            quarter     TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            revenue_millions REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (category_id) REFERENCES revenue_categories(id)
        )
        """
    )

    conn.commit()


def _get_or_create_id(cur: sqlite3.Cursor, table: str, column: str, value: str) -> int:
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table} ({column}) VALUES (?)", (value,))
    return cur.lastrowid


def _populate_dim_tables(cur: sqlite3.Cursor) -> Tuple[Dict[str, int], Dict[int, int], Dict[str, int]]:
    # Segments we care about + some distractors
    segment_names = [
        "Investing & Lending",
        "Institutional Client Services",
        "Investment Management",
        "Consumer & Wealth Management",  # noise
    ]

    year_values = [2011, 2012, 2013, 2014]

    category_names = [
        # I&L categories
        "equity securities",
        "debt securities and loans",
        "other",
        # Other segment-specific or generic categories for distraction
        "commissions",
        "fees",
        "market making",
    ]

    segment_ids: Dict[str, int] = {}
    year_ids: Dict[int, int] = {}
    category_ids: Dict[str, int] = {}

    # Insert segments
    for s in segment_names:
        segment_ids[s] = _get_or_create_id(cur, "segments", "name", s)

    # Insert years
    for y in year_values:
        year_ids[y] = _get_or_create_id(cur, "years", "year", y)

    # Insert categories
    for c in category_names:
        category_ids[c] = _get_or_create_id(cur, "revenue_categories", "category_name", c)

    return segment_ids, year_ids, category_ids


def _populate_fact_tables(conn: sqlite3.Connection, segment_ids, year_ids, category_ids):
    cur = conn.cursor()

    # Data for the Investing & Lending segment (truthful data required for the task)
    investing_lending_annual = {
        2011: {
            "equity securities": 603,
            "debt securities and loans": 96,
            "other": 1443,
        },
        2012: {
            "equity securities": 2800,
            "debt securities and loans": 1850,
            "other": 1241,
        },
        2013: {
            "equity securities": 3930,
            "debt securities and loans": 1947,
            "other": 1141,
        },
        2014: {
            # fabricated but plausible continuity to increase data volume / noise
            "equity securities": 4100,
            "debt securities and loans": 2100,
            "other": 1000,
        },
    }

    # Distractor data for other segments (totally fabricated values)
    other_segment_annual = {
        "Institutional Client Services": {
            2013: {
                "commissions": 2500,
                "fees": 900,
                "market making": 5200,
            }
        },
        "Investment Management": {
            2013: {
                "fees": 3800,
                "commissions": 650,
            }
        },
        "Consumer & Wealth Management": {
            2013: {
                "fees": 1200,
                "commissions": 300,
            }
        },
    }

    # Helper to insert annual rows & compute totals
    def insert_annual(segment_name: str, year_int: int, category_map: Dict[str, float]):
        seg_id = segment_ids[segment_name]
        yr_id = year_ids[year_int]
        total = 0.0
        for cat_name, value in category_map.items():
            cat_id = category_ids[cat_name]
            cur.execute(
                """
                INSERT INTO segment_revenues (segment_id, year_id, category_id, revenue_millions)
                VALUES (?, ?, ?, ?)
                """,
                (seg_id, yr_id, cat_id, float(value)),
            )
            total += float(value)

        cur.execute(
            """
            INSERT INTO segment_total_revenues (segment_id, year_id, total_revenue_millions)
            VALUES (?, ?, ?)
            """,
            (seg_id, yr_id, total),
        )

    # Insert primary data
    for yr, cat_map in investing_lending_annual.items():
        insert_annual("Investing & Lending", yr, cat_map)

    # Insert distractor data
    for seg_name, per_year in other_segment_annual.items():
        for yr, cat_map in per_year.items():
            insert_annual(seg_name, yr, cat_map)

    # Populate quarterly noise (optional)
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    import random
    for yr in [2013]:
        for q in quarters:
            for cat in ["equity securities", "debt securities and loans", "other"]:
                revenue = investing_lending_annual[yr][cat] / 4 + random.uniform(-20, 20)
                cur.execute(
                    """
                    INSERT INTO quarterly_segment_revenues (segment_id, fiscal_year, quarter, category_id, revenue_millions)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        segment_ids["Investing & Lending"],
                        yr,
                        q,
                        category_ids[cat],
                        round(revenue, 2),
                    ),
                )

    conn.commit()


# ---------------------- main entry-point ---------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with added complexity."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored"
    )
    args = parser.parse_args()

    # If DB exists, trash it so repeated runs behave cleanly
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        _create_tables(conn)
        cur = conn.cursor()
        segment_ids, year_ids, category_ids = _populate_dim_tables(cur)
        _populate_fact_tables(conn, segment_ids, year_ids, category_ids)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
