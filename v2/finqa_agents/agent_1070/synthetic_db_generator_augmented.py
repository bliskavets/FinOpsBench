import argparse
import sqlite3
from pathlib import Path
import random
import datetime

"""
synthetic_db_generator_augmented.py
===================================
Builds a *richer* SQLite schema than the original generator so that an agent has
more potential paths (and also more traps) when trying to answer the question
"What percentage of worldwide distribution-channel doors as of 31-Mar-2012 were
in the Americas?".

Key design goals:
1.  Split the previously single table into multiple related tables so that an
    agent needs to perform at least two joins (or, through the higher-level
    tools that will wrap those joins, two or more tool invocations).
2.  Add extra years (2010–2014) so that the agent must explicitly filter for
    fiscal-year 2012 data.
3.  Introduce additional, irrelevant metrics ("revenue", "shop_within_shops",
    etc.) that can mislead a careless agent.

Schema overview
---------------
continents
    id             INTEGER  PK
    name           TEXT     e.g. "The Americas", "Europe", "Asia"

metrics
    id             INTEGER  PK
    continent_id   INTEGER  FK -> continents.id
    fiscal_year    INTEGER  Four-digit fiscal year (e.g. 2012)
    metric_name    TEXT     e.g. "doors", "revenue"
    metric_value   REAL     metric value (doors stored as INTEGER but kept as
                             REAL to simplify schema)

worldwide_totals
    id             INTEGER  PK
    fiscal_year    INTEGER
    metric_name    TEXT     Same domain as metrics.metric_name
    metric_value   REAL

The correct answer is derivable by:
    1. Reading continents to obtain the ID for "The Americas".
    2. Reading metrics for (continent_id, fiscal_year=2012, metric_name='doors').
    3. Reading worldwide_totals for (fiscal_year=2012, metric_name='doors').
    4. Computing percentage.

Several distractor rows for other fiscal years and metrics are generated to
increase complexity.
"""

def build_schema(con: sqlite3.Connection):
    cur = con.cursor()

    cur.execute("PRAGMA foreign_keys = ON")

    # Drop existing tables to keep the script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS worldwide_totals;
        DROP TABLE IF EXISTS continents;
        """
    )

    cur.execute(
        """
        CREATE TABLE continents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            continent_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL,
            FOREIGN KEY (continent_id) REFERENCES continents(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE worldwide_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL
        )
        """
    )

    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # 1. Continents ---------------------------------------------------------
    continents = [
        ("The Americas",),
        ("Europe",),
        ("Asia",),
        ("Africa",),           # totally irrelevant rows (further distractions)
        ("Oceania",),
    ]
    cur.executemany("INSERT INTO continents (name) VALUES (?)", continents)

    # Helper to fetch continent_id by name
    cur.execute("SELECT id, name FROM continents")
    continent_id_by_name = {name: cid for cid, name in cur.fetchall()}

    # 2. Metrics ------------------------------------------------------------
    # Ground-truth figures for fiscal-year 2012 (doors metric only)
    truth_2012 = {
        "The Americas": 6587,
        "Europe": 4377,
        "Asia": 83,
    }
    worldwide_total_doors_2012 = 11047

    # Fiscal years we will include
    fiscal_years = [2010, 2011, 2012, 2013, 2014]

    metric_rows = []
    random.seed(42)

    for fy in fiscal_years:
        for continent_name in continent_id_by_name.keys():
            cid = continent_id_by_name[continent_name]

            # doors metric --------------------------------------------------
            if fy == 2012 and continent_name in truth_2012:
                doors_value = truth_2012[continent_name]
            else:
                # fabricate plausible but incorrect numbers for other years or
                # for continents not in disclosure
                doors_value = random.randint(50, 8000)
            metric_rows.append((cid, fy, "doors", doors_value))

            # Add a *distractor* metric: revenue (in millions USD)
            revenue_value = round(random.uniform(100.0, 2500.0), 2)
            metric_rows.append((cid, fy, "revenue", revenue_value))

            # Another distractor metric: shop_within_shops
            sws_value = random.randint(200, 20000)
            metric_rows.append((cid, fy, "shop_within_shops", sws_value))

    cur.executemany(
        """
        INSERT INTO metrics (continent_id, fiscal_year, metric_name, metric_value)
        VALUES (?, ?, ?, ?)
        """,
        metric_rows,
    )

    # 3. Worldwide totals ---------------------------------------------------
    total_rows = []
    for fy in fiscal_years:
        if fy == 2012:
            doors_total = worldwide_total_doors_2012
        else:
            doors_total = random.randint(7000, 14000)
        total_rows.append((fy, "doors", doors_total))

        # Add totals for the distractor metrics as well
        total_rows.append((fy, "revenue", round(random.uniform(500.0, 6000.0), 2)))
        total_rows.append((fy, "shop_within_shops", random.randint(5000, 40000)))

    cur.executemany(
        """
        INSERT INTO worldwide_totals (fiscal_year, metric_name, metric_value)
        VALUES (?, ?, ?)
        """,
        total_rows,
    )

    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(str(output_path))
    try:
        build_schema(con)
        populate_data(con)
    finally:
        con.close()

    print(f"Augmented synthetic database created at {output_path.resolve()}")


if __name__ == "__main__":
    main()
