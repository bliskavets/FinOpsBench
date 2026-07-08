import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a connection (over-write if the file already exists)."""
    conn = sqlite3.connect(db_path)
    # Ensure FK constraints are enforced
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def execute_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script."""
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()


# -----------------------------------------------------------------------------
# Schema definition – we purposefully normalise the simple data into multiple
# related tables to introduce additional hops / joins for the agent.
# -----------------------------------------------------------------------------
SCHEMA_SQL = """
DROP TABLE IF EXISTS metric_values;
DROP TABLE IF EXISTS metric_aliases;
DROP TABLE IF EXISTS metrics;
DROP TABLE IF EXISTS fiscal_years;

-- dimension with one row per metric (canonical name)
CREATE TABLE metrics (
    metric_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_name   TEXT NOT NULL UNIQUE,
    category      TEXT
);

-- optional alternate names that can be used to reference the same metric
CREATE TABLE metric_aliases (
    alias_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_id   INTEGER NOT NULL,
    alias_name  TEXT NOT NULL UNIQUE,
    FOREIGN KEY(metric_id) REFERENCES metrics(metric_id) ON DELETE CASCADE
);

-- dimension for fiscal years (allows extra descriptive columns later)
CREATE TABLE fiscal_years (
    fiscal_year_id INTEGER PRIMARY KEY AUTOINCREMENT,
    year           INTEGER NOT NULL UNIQUE,
    notes          TEXT
);

-- fact table: each row is a value for (metric, fiscal_year)
CREATE TABLE metric_values (
    metric_id       INTEGER NOT NULL,
    fiscal_year_id  INTEGER NOT NULL,
    value_millions  REAL NOT NULL,
    PRIMARY KEY (metric_id, fiscal_year_id),
    FOREIGN KEY(metric_id) REFERENCES metrics(metric_id) ON DELETE CASCADE,
    FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(fiscal_year_id) ON DELETE CASCADE
);
"""

# -----------------------------------------------------------------------------
# Data insertion helpers
# -----------------------------------------------------------------------------


def add_fiscal_years(conn: sqlite3.Connection, years: List[int]):
    cur = conn.cursor()
    for yr in years:
        cur.execute(
            "INSERT OR IGNORE INTO fiscal_years (year, notes) VALUES (?, ?)",
            (yr, f"Auto-generated data for fiscal year {yr}"),
        )
    conn.commit()


def get_fiscal_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT fiscal_year_id FROM fiscal_years WHERE year = ?", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {year} not found in table.")
    return row[0]


def add_metric(conn: sqlite3.Connection, metric_name: str, category: str = None,
               aliases: List[str] = None) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO metrics (metric_name, category) VALUES (?, ?)",
        (metric_name, category),
    )
    metric_id = cur.lastrowid
    if aliases:
        for al in aliases:
            cur.execute(
                "INSERT INTO metric_aliases (metric_id, alias_name) VALUES (?, ?)",
                (metric_id, al),
            )
    conn.commit()
    return metric_id


def add_metric_value(conn: sqlite3.Connection, metric_id: int, year: int, value: float):
    fiscal_id = get_fiscal_year_id(conn, year)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO metric_values (metric_id, fiscal_year_id, value_millions) VALUES (?,?,?)",
        (metric_id, fiscal_id, value),
    )
    conn.commit()


# -----------------------------------------------------------------------------
# Seed data that match the narrative + decoy data to increase complexity
# -----------------------------------------------------------------------------

TARGET_METRIC = "net earnings including earnings attributable to redeemable and noncontrolling interests"
TARGET_VALUES = {2018: 2163.0, 2017: 1701.1, 2016: 1736.8}
TARGET_ALIASES = [
    "net earnings including redeemable + non-controlling interests",
    "net earnings w/ redeemable & noncontrolling interests",
]

DECOY_METRICS: List[Tuple[str, str]] = [
    ("total revenue", "revenue"),
    ("operating income", "profit"),
    ("gross margin", "margin"),
    ("cash and cash equivalents", "liquidity"),
    ("capital expenditures", "capex"),
]


def seed_data(conn: sqlite3.Connection):
    years = [2016, 2017, 2018, 2019, 2020, 2021]  # include extra irrelevant years
    add_fiscal_years(conn, years)

    # Insert target metric first so we know its id
    target_metric_id = add_metric(conn, TARGET_METRIC, category="profit", aliases=TARGET_ALIASES)
    for yr, val in TARGET_VALUES.items():
        add_metric_value(conn, target_metric_id, yr, val)

    # Populate decoy metrics with random values across all years
    for metric_name, cat in DECOY_METRICS:
        m_id = add_metric(conn, metric_name, category=cat)
        for yr in years:
            # generate some plausible but irrelevant numbers
            rnd_val = round(random.uniform(500, 5000), 1)
            add_metric_value(conn, m_id, yr, rnd_val)

    # Insert a handful of extra alias variants for decoy metrics to further clutter search results
    cur = conn.cursor()
    cur.execute("SELECT metric_id, metric_name FROM metrics WHERE metric_name <> ?", (TARGET_METRIC,))
    for metric_id, metric_name in cur.fetchall():
        alias = f"{metric_name} (rolling)"
        cur.execute("INSERT OR IGNORE INTO metric_aliases (metric_id, alias_name) VALUES (?,?)", (metric_id, alias))
    conn.commit()


# -----------------------------------------------------------------------------
# Main entry point
# -----------------------------------------------------------------------------

def build_database(db_path: str):
    conn = create_connection(db_path)
    try:
        execute_script(conn, SCHEMA_SQL)
        seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create")
    args = parser.parse_args()

    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)
    build_database(args.output)


if __name__ == "__main__":
    main()
