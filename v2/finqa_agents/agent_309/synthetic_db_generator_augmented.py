"""synthetic_db_generator_augmented.py

Augmented synthetic finance database generator.

Compared with the base generator, we make the schema noticeably more
complex so that an LLM agent has to reason through several hops (years →
divisions → amounts → aggregation) before it can arrive at the cash-flow
figures required to answer the business question.

The key idea is that *consolidated* cash-flow numbers are no longer
stored explicitly.  Instead, cash flow is broken down by *division* for
each fiscal year.  To obtain the consolidated amount for e.g. 2012 the
agent will have to retrieve the list of relevant divisions, fetch the
cash-flow amount for each division for that year, and sum them.

We also add distractor tables/rows (additional metrics, extra years,
non-core divisions) that are irrelevant to the target question.

Tables created:

1. fiscal_year (id INTEGER PK, year INTEGER UNIQUE)
2. division    (id INTEGER PK, name TEXT UNIQUE, status TEXT)
3. cash_flow   (id INTEGER PK, year_id INTEGER, division_id INTEGER,
                amount_million REAL,
                FOREIGN KEY(year_id)     REFERENCES fiscal_year(id),
                FOREIGN KEY(division_id) REFERENCES division(id))
4. metric      (id INTEGER PK, name TEXT UNIQUE)      -- distractor
5. metric_value(id INTEGER PK, year_id INTEGER, metric_id INTEGER,
                amount_million REAL)                  -- distractor

Only the cash_flow table is actually needed for the answer, but the
others provide realistic clutter.
"""

import argparse
import sqlite3
import random
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Core data that MUST be present for the question
# ---------------------------------------------------------------------------
# We choose three core divisions whose cash-flow amounts add up to the
# consolidated figures given in the scenario text.
CORE_DIVISIONS = [
    ("Cereal"  , "active"),
    ("Snacks"  , "active"),
    ("Frozen"  , "active"),
]

TARGET_YEARS = [2010, 2011, 2012]

aaa = {
    2010: [200, 250,  84],   # sum = 534
    2011: [400, 450, 151],   # sum = 1,001
    2012: [500, 550, 175],   # sum = 1,225
}

# ---------------------------------------------------------------------------
# Distractor data – extra years, divisions and metrics
# ---------------------------------------------------------------------------
EXTRA_YEARS = [2008, 2009, 2013, 2014]

EXTRA_DIVISIONS = [
    ("International", "active"),
    ("DiscontinuedBrands", "inactive"),
]

# Random seed so that each run creates the same "random" numbers; makes
# the tests deterministic.
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

# Example additional corporate-level metrics to clutter the DB.
EXTRA_METRICS = [
    ("net_sales", lambda yr: random.uniform(10000, 15000)),
    ("operating_income", lambda yr: random.uniform(1000, 2000)),
    ("capital_expenditures", lambda yr: random.uniform(300, 800)),
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_year (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS division (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL DEFAULT 'active'
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id       INTEGER NOT NULL,
            division_id   INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY(year_id)     REFERENCES fiscal_year(id),
            FOREIGN KEY(division_id) REFERENCES division(id)
        );
        """
    )

    # Distractor metric tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_value (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id       INTEGER NOT NULL,
            metric_id     INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY(year_id) REFERENCES fiscal_year(id),
            FOREIGN KEY(metric_id) REFERENCES metric(id)
        );
        """
    )

    conn.commit()


def insert_fiscal_years(conn: sqlite3.Connection, years: List[int]):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_year (year) VALUES (?);",
        [(y,) for y in years],
    )
    conn.commit()


def insert_divisions(conn: sqlite3.Connection, divisions: List[Tuple[str, str]]):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO division (name, status) VALUES (?, ?);",
        divisions,
    )
    conn.commit()


def fetch_id_map(conn: sqlite3.Connection, table: str) -> dict:
    """Return dict mapping 'name' or 'year' → id for the given table."""
    cur = conn.cursor()
    if table == "fiscal_year":
        cur.execute("SELECT id, year FROM fiscal_year;")
        return {row[1]: row[0] for row in cur.fetchall()}
    elif table == "division":
        cur.execute("SELECT id, name FROM division;")
        return {row[1]: row[0] for row in cur.fetchall()}
    elif table == "metric":
        cur.execute("SELECT id, name FROM metric;")
        return {row[1]: row[0] for row in cur.fetchall()}
    else:
        raise ValueError(f"Unknown table {table}")


def insert_cash_flow_core(conn: sqlite3.Connection):
    """Insert deterministic cash-flow data for 2010-2012 and core divisions."""
    year_id_map = fetch_id_map(conn, "fiscal_year")
    div_id_map  = fetch_id_map(conn, "division")
    cur = conn.cursor()

    rows = []
    for year, amounts in aaa.items():
        for division_name, amount in zip([d[0] for d in CORE_DIVISIONS], amounts):
            rows.append((year_id_map[year], div_id_map[division_name], amount))

    cur.executemany(
        "INSERT INTO cash_flow (year_id, division_id, amount_million) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def insert_cash_flow_distractors(conn: sqlite3.Connection):
    """Insert randomised cash-flow data for extra years and divisions."""
    year_id_map = fetch_id_map(conn, "fiscal_year")
    div_id_map  = fetch_id_map(conn, "division")

    cur = conn.cursor()
    rows = []
    # Random numbers for *all* divisions (core + extra) in the extra years
    all_division_names = [d[0] for d in CORE_DIVISIONS + EXTRA_DIVISIONS]
    for year in EXTRA_YEARS:
        for div in all_division_names:
            random_value = random.uniform(50, 600)  # completely irrelevant
            rows.append((year_id_map[year], div_id_map[div], round(random_value, 2)))

    cur.executemany(
        "INSERT INTO cash_flow (year_id, division_id, amount_million) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def insert_metrics(conn: sqlite3.Connection):
    """Populate metric & metric_value tables with random data (distractors)."""
    cur = conn.cursor()
    # Insert metric names
    cur.executemany(
        "INSERT OR IGNORE INTO metric (name) VALUES (?);",
        [(m[0],) for m in EXTRA_METRICS],
    )
    conn.commit()

    metric_id_map = fetch_id_map(conn, "metric")
    year_id_map   = fetch_id_map(conn, "fiscal_year")

    rows = []
    for year in TARGET_YEARS + EXTRA_YEARS:
        for m_name, generator in EXTRA_METRICS:
            rows.append((year_id_map[year], metric_id_map[m_name], round(generator(year), 2)))

    cur.executemany(
        "INSERT INTO metric_value (year_id, metric_id, amount_million) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)

        # Insert reference data
        insert_fiscal_years(conn, TARGET_YEARS + EXTRA_YEARS)
        insert_divisions(conn, CORE_DIVISIONS + EXTRA_DIVISIONS)

        # Insert main and distractor fact tables
        insert_cash_flow_core(conn)
        insert_cash_flow_distractors(conn)
        insert_metrics(conn)

    finally:
        conn.close()


if __name__ == "__main__":
    main()
