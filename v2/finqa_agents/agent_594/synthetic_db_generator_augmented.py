import argparse
import os
import random
import sqlite3
from pathlib import Path

###############################################################
# synthetic_db_generator_augmented.py (FIXED)
# -------------------------------------------------------------
# This script builds a more sophisticated SQLite database than
# the one used in the "basic" environment.  The objective is to
# lengthen the reasoning path an agent must follow by introducing
# multiple dimensions (metric, year, business unit) and a layer
# of indirection (aliases) while still keeping the ground-truth
# numbers required to answer the target question.
###############################################################


def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection, ensuring the parent directory exists."""
    parent = Path(db_path).resolve().parent
    parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    """Create tables for metrics, years, aliases, and facts."""
    cur = conn.cursor()

    # Dimension tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_metric (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_year (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_business_unit (
            bu_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Alias table to add an extra hop
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_alias (
            alias TEXT PRIMARY KEY,
            metric_id INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES dim_metric(metric_id)
        );
        """
    )

    # Fact table (many-to-many across metric / year / business unit)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_financials (
            metric_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            bu_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            PRIMARY KEY (metric_id, year_id, bu_id),
            FOREIGN KEY (metric_id) REFERENCES dim_metric(metric_id),
            FOREIGN KEY (year_id)   REFERENCES dim_year(year_id),
            FOREIGN KEY (bu_id)     REFERENCES dim_business_unit(bu_id)
        );
        """
    )

    conn.commit()


def populate_dimensions(conn: sqlite3.Connection):
    """Populate dimension tables with deterministic content."""
    cur = conn.cursor()

    # 1️⃣  Metrics we care about + distractors
    metric_names = [
        "total operating revenues",
        "total freight revenues",
        "agricultural products revenues",
        "automotive revenues",
        "chemicals revenues",
        "coal revenues",
        "net income",
        "capital expenditures",
    ]
    cur.executemany("INSERT OR IGNORE INTO dim_metric (name) VALUES (?);", [(m,) for m in metric_names])

    # 2️⃣  Years 2010-2020
    years = list(range(2010, 2021))
    cur.executemany("INSERT OR IGNORE INTO dim_year (year) VALUES (?);", [(y,) for y in years])

    # 3️⃣  Business units (single consolidated unit + decoys)
    bu_names = [
        "consolidated",
        "rail operations",
        "logistics services",
        "real estate",
    ]
    cur.executemany("INSERT OR IGNORE INTO dim_business_unit (name) VALUES (?);", [(b,) for b in bu_names])

    conn.commit()


# ------------------------------------------------------------------
# 🔧  Helper utilities
# ------------------------------------------------------------------

def _get_id(cur: sqlite3.Cursor, table: str, lookup_column: str, lookup_value):
    """Generic helper that returns the PK id for a value in a dimension table.

    Args:
        cur: sqlite cursor
        table: table name (dim_metric, dim_year, dim_business_unit)
        lookup_column: column used for lookup (e.g., "name", "year")
        lookup_value: value to look up
    Returns:
        The integer primary-key ID.
    """
    # Map table => primary-key column name
    id_column_map = {
        "dim_metric": "metric_id",
        "dim_year": "year_id",
        "dim_business_unit": "bu_id",
    }
    id_col = id_column_map[table]
    cur.execute(f"SELECT {id_col} FROM {table} WHERE {lookup_column}=?", (lookup_value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value '{lookup_value}' not found in {table}")
    return row[0]


def populate_aliases(conn: sqlite3.Connection):
    """Introduce aliases that map to metric IDs to add indirection."""
    cur = conn.cursor()

    # Map a few aliases
    alias_pairs = {
        "opr": "total operating revenues",
        "operating rev": "total operating revenues",
        "tor": "total operating revenues",
        "tfr": "total freight revenues",
    }

    for alias, true_name in alias_pairs.items():
        metric_id_val = _get_id(cur, "dim_metric", "name", true_name)
        cur.execute(
            "INSERT OR IGNORE INTO metric_alias (alias, metric_id) VALUES (?, ?);",
            (alias, metric_id_val),
        )

    conn.commit()


def populate_fact_table(conn: sqlite3.Connection):
    """Fill fact table with both relevant and irrelevant data."""
    cur = conn.cursor()

    # Helper lambdas for IDs
    metric_id = lambda name: _get_id(cur, "dim_metric", "name", name)
    year_id = lambda yr: _get_id(cur, "dim_year", "year", yr)
    bu_id = lambda name: _get_id(cur, "dim_business_unit", "name", name)

    consolidated_bu = bu_id("consolidated")

    # 1️⃣  Ground-truth numbers for the target metric (consolidated BU)
    ground_truth = {
        2012: 20926,
        2013: 21963,
        2014: 23988,
    }
    m_id = metric_id("total operating revenues")
    for yr, amt in ground_truth.items():
        cur.execute(
            "INSERT OR IGNORE INTO fact_financials (metric_id, year_id, bu_id, amount) VALUES (?, ?, ?, ?);",
            (m_id, year_id(yr), consolidated_bu, amt),
        )

    # 2️⃣  Populate decoy data to increase search space
    random.seed(42)  # deterministic noise
    other_metrics = [
        "total freight revenues",
        "agricultural products revenues",
        "automotive revenues",
        "chemicals revenues",
        "coal revenues",
        "net income",
        "capital expenditures",
    ]
    bu_names = ["consolidated", "rail operations", "logistics services", "real estate"]
    for metric in other_metrics:
        mid = metric_id(metric)
        for yr in range(2010, 2021):
            base_amt = random.randint(1_000, 50_000)
            for bu_name in bu_names:
                # small random variation by BU
                jitter = random.randint(-200, 200)
                cur.execute(
                    "INSERT OR IGNORE INTO fact_financials (metric_id, year_id, bu_id, amount) VALUES (?, ?, ?, ?);",
                    (mid, year_id(yr), bu_id(bu_name), base_amt + jitter),
                )

    conn.commit()


# ------------------------------------------------------------------
# CLI entry-point
# ------------------------------------------------------------------

def main(db_path: str):
    with create_connection(db_path) as conn:
        create_schema(conn)
        populate_dimensions(conn)
        populate_aliases(conn)
        populate_fact_table(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic financial database with richer schema.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten.",
    )
    args = parser.parse_args()

    main(args.output)
