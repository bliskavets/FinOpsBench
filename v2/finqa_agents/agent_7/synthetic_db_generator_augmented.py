import argparse
import os
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a **richer, more realistic** SQLite database that still
contains all the information required to answer the question:

    "In 2019 what was the percent of the net earnings to the net cash
     provided by operating activities?"

Compared with the minimal version produced earlier, the augmented DB introduces
additional tables, many extra metrics, multiple fiscal years, and a separate
category dimension.  The information path to the desired numbers therefore
requires a few relational hops instead of a single lookup.

Schema (ER-style)
=================
categories (category_id PK, category_name)
metrics     (metric_id PK, metric_name, category_id FK)
fiscal_data (metric_id FK, fiscal_year, amount_millions, PRIMARY KEY(metric_id, fiscal_year))

Key design choices for added complexity
---------------------------------------
1.  Several **irrelevant metrics** are inserted for each year so an agent must
    disambiguate using the right keywords.
2.  Multiple **fiscal years** (2017-2021) are present, forcing a filter on the
    correct year (2019).
3.  The textual *metric_name* is stored once in `metrics` while the numerical
    values live in `fiscal_data`, requiring at least one JOIN.
4.  Categories add one extra hop that is not strictly necessary for the task
    but makes the DB more realistic.

The ground-truth values embedded in the data match those used in the initial
(simple) database:
    • Net earnings 2019  … 1786.2
    • Net cash from ops 2019 … 2807.0

All other numbers are randomly generated within plausible ranges so they act as
noise.
"""

# ---------------------------------------------------------------------------
# Configuration helpers                                                      
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

CATEGORY_DEFINITIONS: List[str] = [
    "Profitability Metrics",
    "Cash-Flow Metrics",
    "Balance Sheet Metrics",
]


# ---------------------------------------------------------------------------
# SQLite helpers                                                             
# ---------------------------------------------------------------------------

def _connect(db_path: Path) -> sqlite3.Connection:
    """Create a connection *and* make sure foreign keys are enforced."""
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS metrics (
            metric_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name   TEXT NOT NULL UNIQUE,
            category_id   INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );

        CREATE TABLE IF NOT EXISTS fiscal_data (
            metric_id       INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            amount_millions REAL     NOT NULL,
            PRIMARY KEY (metric_id, fiscal_year),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population logic                                                      
# ---------------------------------------------------------------------------

def _insert_categories(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT OR IGNORE INTO categories (category_name) VALUES (?);",
        [(name,) for name in CATEGORY_DEFINITIONS],
    )
    conn.commit()


def _category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute(
        "SELECT category_id FROM categories WHERE category_name = ?;", (name,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{name}' not found even though it was just inserted.")
    return int(row[0])


def _insert_metric(conn: sqlite3.Connection, metric_name: str, category: str) -> int:
    """Insert (or fetch existing) metric and return its id."""
    cat_id = _category_id(conn, category)
    conn.execute(
        "INSERT OR IGNORE INTO metrics (metric_name, category_id) VALUES (?, ?);",
        (metric_name, cat_id),
    )
    conn.commit()
    cur = conn.execute("SELECT metric_id FROM metrics WHERE metric_name = ?;", (metric_name,))
    return int(cur.fetchone()[0])


def _populate_fiscal_data(conn: sqlite3.Connection):
    RAND = random.Random(42)  # reproducibility

    # 1️⃣  Relevant metrics ---------------------------------------------------
    net_earnings_metric = _insert_metric(
        conn,
        "Net earnings including earnings attributable to redeemable and noncontrolling interests as reported",
        "Profitability Metrics",
    )
    operating_cash_metric = _insert_metric(
        conn,
        "Net cash provided by operating activities",
        "Cash-Flow Metrics",
    )

    # Insert true values for 2019 plus random for other years
    for year in range(2017, 2022):  # 2017–2021 inclusive
        if year == 2019:
            net_earnings = 1786.2
            operating_cash = 2807.0
        else:
            # Generate a plausible but irrelevant value
            net_earnings = round(RAND.uniform(1500, 2500), 1)
            operating_cash = round(RAND.uniform(2400, 3200), 1)
        conn.execute(
            "INSERT INTO fiscal_data (metric_id, fiscal_year, amount_millions) VALUES (?, ?, ?);",
            (net_earnings_metric, year, net_earnings),
        )
        conn.execute(
            "INSERT INTO fiscal_data (metric_id, fiscal_year, amount_millions) VALUES (?, ?, ?);",
            (operating_cash_metric, year, operating_cash),
        )

    # 2️⃣  Irrelevant noise metrics ------------------------------------------
    noise_metrics: List[Tuple[str, str]] = [
        ("Operating profit", "Profitability Metrics"),
        ("Free cash flow", "Cash-Flow Metrics"),
        ("Total assets", "Balance Sheet Metrics"),
        ("Capital expenditures", "Cash-Flow Metrics"),
        ("Shareholder equity", "Balance Sheet Metrics"),
    ]

    for name, category in noise_metrics:
        m_id = _insert_metric(conn, name, category)
        for year in range(2017, 2022):
            amount = round(RAND.uniform(500, 5000), 1)
            conn.execute(
                "INSERT INTO fiscal_data (metric_id, fiscal_year, amount_millions) VALUES (?, ?, ?);",
                (m_id, year, amount),
            )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point                                                                
# ---------------------------------------------------------------------------

def build_database(db_path: Path = DEFAULT_DB_PATH):
    """Create the augmented synthetic DB from scratch at *db_path*."""
    # Ensure deterministic builds
    if db_path.exists():
        os.remove(db_path)

    with _connect(db_path) as conn:
        _create_schema(conn)
        _insert_categories(conn)
        _populate_fiscal_data(conn)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic financial database for the QA task.")
    parser.add_argument(
        "--output",
        type=str,
        default=str(DEFAULT_DB_PATH),
        help="Where to create the SQLite file (default: synthetic_finance.db beside this script).",
    )
    args = parser.parse_args()
    build_database(Path(args.output))


if __name__ == "__main__":
    main()