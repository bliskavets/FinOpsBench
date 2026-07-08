import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Augmented synthetic-database generator
======================================

We make the schema noticeably more relational than in the initial version so
that an agent must traverse additional tables (years, metrics, units, …) to
obtain the required numbers.  We also seed the DB with a variety of *irrelevant*
metrics/years/units so that uninformed tool usage is more likely to pick up
noise.

Schema overview
---------------
1.  years
        year_id         INTEGER PRIMARY KEY
        calendar_year   INTEGER UNIQUE        -- e.g. 2007, 2008 …

2.  units
        unit_id         INTEGER PRIMARY KEY
        unit_name       TEXT UNIQUE           -- "million", "billion", "%", …
        to_million_mult REAL                  -- multiplier to convert to
                                               millions of USD ( % has NULL)

3.  metrics
        metric_id       INTEGER PRIMARY KEY
        name            TEXT UNIQUE           -- canonical snake-case name
        category        TEXT                  -- e.g. "revenue", "expense" …

4.  metric_facts
        metric_id       INTEGER  FK → metrics.metric_id
        year_id         INTEGER  FK → years.year_id
        value           REAL
        unit_id         INTEGER  FK → units.unit_id
        PRIMARY KEY (metric_id, year_id)

5.  metric_deltas
        from_year_id    INTEGER  FK → years.year_id
        to_year_id      INTEGER  FK → years.year_id
        metric_id       INTEGER  FK → metrics.metric_id
        delta_value     REAL                    -- to_year − from_year
        unit_id         INTEGER  FK → units.unit_id
        PRIMARY KEY (from_year_id, to_year_id, metric_id)

The answer to our target question can still be derived in ≥2 hops but now
requires indirections:
    • year → year_id                          (years)
    • metric name → metric_id                (metrics)
    • fetch 2008 value from metric_facts      (joins 3 tables)
    • convert via units                       (units)
    • fetch YOY delta from metric_deltas      (joins 4 tables)

Additional irrelevant data are inserted to complicate exhaustive search.
"""

def generate_augmented_db(db_path: str):
    # Ensure idempotency for the grader.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables -----------------------------------------------------
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE years (
            year_id       INTEGER PRIMARY KEY,
            calendar_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE units (
            unit_id         INTEGER PRIMARY KEY,
            unit_name       TEXT    UNIQUE NOT NULL,
            to_million_mult REAL               -- NULL when not applicable
        );

        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY,
            name      TEXT UNIQUE NOT NULL,
            category  TEXT
        );

        CREATE TABLE metric_facts (
            metric_id INTEGER NOT NULL,
            year_id   INTEGER NOT NULL,
            value     REAL    NOT NULL,
            unit_id   INTEGER NOT NULL,
            PRIMARY KEY (metric_id, year_id),
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id),
            FOREIGN KEY(year_id)   REFERENCES years(year_id),
            FOREIGN KEY(unit_id)   REFERENCES units(unit_id)
        );

        CREATE TABLE metric_deltas (
            from_year_id INTEGER NOT NULL,
            to_year_id   INTEGER NOT NULL,
            metric_id    INTEGER NOT NULL,
            delta_value  REAL    NOT NULL,
            unit_id      INTEGER NOT NULL,
            PRIMARY KEY (from_year_id, to_year_id, metric_id),
            FOREIGN KEY(from_year_id) REFERENCES years(year_id),
            FOREIGN KEY(to_year_id)   REFERENCES years(year_id),
            FOREIGN KEY(metric_id)    REFERENCES metrics(metric_id),
            FOREIGN KEY(unit_id)      REFERENCES units(unit_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed reference tables (years, units, metrics) ---------------------
    # ------------------------------------------------------------------
    years: List[int] = [2006, 2007, 2008, 2009, 2010]
    cur.executemany("INSERT INTO years (calendar_year) VALUES (?);", [(y,) for y in years])

    # units: million, billion, percent
    unit_rows: List[Tuple[str, float]] = [
        ("million", 1.0),
        ("billion", 1000.0),
        ("percent", None),
    ]
    cur.executemany("INSERT INTO units (unit_name, to_million_mult) VALUES (?, ?);", unit_rows)

    # metrics: include several red-herring ones
    metrics: List[Tuple[str, str]] = [
        ("investment_advisory_revenue", "revenue"),
        ("net_operating_income", "income"),
        ("assets_under_management", "aum"),
        ("operating_expenses", "expense"),
    ]
    cur.executemany("INSERT INTO metrics (name, category) VALUES (?, ?);", metrics)

    # Helper lambdas
    fetch_year_id = lambda yr: cur.execute("SELECT year_id FROM years WHERE calendar_year=?", (yr,)).fetchone()[0]
    fetch_unit_id = lambda u: cur.execute("SELECT unit_id FROM units WHERE unit_name=?", (u,)).fetchone()[0]
    fetch_metric_id = lambda m: cur.execute("SELECT metric_id FROM metrics WHERE name=?", (m,)).fetchone()[0]

    # ------------------------------------------------------------------
    # Insert metric facts ------------------------------------------------
    # ------------------------------------------------------------------
    m_invest_rev = fetch_metric_id("investment_advisory_revenue")
    u_billion    = fetch_unit_id("billion")

    # Target fact: 2008 value = 1.76 billion
    cur.execute(
        "INSERT INTO metric_facts (metric_id, year_id, value, unit_id) VALUES (?,?,?,?);",
        (
            m_invest_rev,
            fetch_year_id(2008),
            1.76,
            u_billion,
        ),
    )

    # A few irrelevant facts (noise)
    irrelevant_facts: List[Tuple[str, int, float, str]] = [
        ("net_operating_income", 2008, 848.5, "million"),
        ("assets_under_management", 2008, 358.2, "billion"),
        ("operating_expenses", 2008, 1270, "million"),
        ("net_operating_income", 2007, 996.4, "million"),
    ]

    for metric_name, year, value, unit_nm in irrelevant_facts:
        cur.execute(
            "INSERT INTO metric_facts (metric_id, year_id, value, unit_id) VALUES (?,?,?,?);",
            (
                fetch_metric_id(metric_name),
                fetch_year_id(year),
                value,
                fetch_unit_id(unit_nm),
            ),
        )

    # ------------------------------------------------------------------
    # Insert metric deltas ----------------------------------------------
    # ------------------------------------------------------------------
    u_million = fetch_unit_id("million")

    # Target delta: from 2007 ➜ 2008 is −118 million (i.e. 2008 − 2007)
    cur.execute(
        "INSERT INTO metric_deltas (from_year_id, to_year_id, metric_id, delta_value, unit_id) VALUES (?,?,?,?,?);",
        (
            fetch_year_id(2007),
            fetch_year_id(2008),
            m_invest_rev,
            -118.0,
            u_million,
        ),
    )

    # Irrelevant deltas (noise)
    noise_deltas: List[Tuple[str, int, int, float, str]] = [
        ("net_operating_income", 2007, 2008, -147.9, "million"),
        ("assets_under_management", 2007, 2008, -16.0, "billion"),
    ]

    for metric_name, y1, y2, delta_val, unit_nm in noise_deltas:
        cur.execute(
            "INSERT INTO metric_deltas (from_year_id, to_year_id, metric_id, delta_value, unit_id) VALUES (?,?,?,?,?);",
            (
                fetch_year_id(y1),
                fetch_year_id(y2),
                fetch_metric_id(metric_name),
                delta_val,
                fetch_unit_id(unit_nm),
            ),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Target SQLite file path")
    args = parser.parse_args()

    generate_augmented_db(args.output)


if __name__ == "__main__":
    main()
