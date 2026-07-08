import argparse
import os
import random
import sqlite3
from typing import List, Tuple

###############################################################################
# The original (non-augmented) DB generator created a table called
# `financial_metrics` *without* a `metric_name` column.  When this augmented
# generator is executed **on top of the same sqlite file**, the conflicting
# schema leads to an `OperationalError` because SQLite refuses an INSERT that
# references a column that does not exist in the pre-existing table.
#
# To guarantee idempotency we *explicitly drop* the handful of tables that the
# augmented schema overwrites.  This keeps the database self-contained and
# ensures a clean migration path when the script is re-run.
###############################################################################

_RANDOM = random.Random(42)

###############################################################################
# DATABASE SCHEMA (augmented / more granular)
###############################################################################

SCHEMA_SPEC: List[str] = [
    # Programme catalogue
    """
    CREATE TABLE IF NOT EXISTS restructuring_programs (
        program_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        program_name   TEXT UNIQUE NOT NULL,
        description    TEXT
    );
    """,
    # Expense categories (shared across all programmes)
    """
    CREATE TABLE IF NOT EXISTS cost_categories (
        category_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        category_name  TEXT UNIQUE NOT NULL
    );
    """,
    # Granular charge amounts (one row per programme / year / category)
    """
    CREATE TABLE IF NOT EXISTS restructuring_charges (
        program_id     INTEGER NOT NULL,
        fiscal_year    INTEGER NOT NULL,
        category_id    INTEGER NOT NULL,
        amount_million REAL     NOT NULL,
        PRIMARY KEY (program_id, fiscal_year, category_id),
        FOREIGN KEY (program_id)  REFERENCES restructuring_programs(program_id),
        FOREIGN KEY (category_id) REFERENCES cost_categories(category_id)
    );
    """,
    # Generic financial-metric catalogue (note the *metric_name* column!)
    """
    CREATE TABLE IF NOT EXISTS financial_metrics (
        metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
        metric_name TEXT UNIQUE NOT NULL
    );
    """,
    # Metric values by year
    """
    CREATE TABLE IF NOT EXISTS financial_metric_values (
        year       INTEGER NOT NULL,
        metric_id  INTEGER NOT NULL,
        value      REAL    NOT NULL,
        PRIMARY KEY (year, metric_id),
        FOREIGN KEY (metric_id) REFERENCES financial_metrics(metric_id)
    );
    """,
]

###############################################################################
# SEED DATA
###############################################################################

PROGRAMMES: List[Tuple[str, str]] = [
    ("Allied Integration", "Integration of Allied Waste acquisition."),
    ("Legacy Closure", "Legacy landfill closure programme (noise)."),
]

CATEGORIES: List[str] = ["Severance", "Consulting", "Lease Termination"]

METRICS: List[str] = [
    "diluted_earnings_per_share",
    "basic_earnings_per_share",
    "operating_income",
]

# Target figures necessary for the final answer
TARGET_CHARGES = {
    2009: 63.2,
    2010: 11.4,
}

###############################################################################
# Utility helpers
###############################################################################

def split_amount(total: float, parts: int) -> List[float]:
    """Split *total* into *parts* positive numbers that sum to *total*."""
    if parts == 1:
        return [round(total, 2)]

    cuts = sorted(_RANDOM.uniform(0, total) for _ in range(parts - 1))
    segments = [cuts[0]] + [cuts[i + 1] - cuts[i] for i in range(parts - 2)] + [total - cuts[-1]]
    segments = [round(x, 2) for x in segments]
    correction = round(total - sum(segments), 2)
    segments[-1] += correction
    return segments

###############################################################################
# Schema & seed functions
###############################################################################

def drop_conflicting_tables(conn: sqlite3.Connection):
    """Remove tables whose legacy schema conflicts with the augmented version."""
    cur = conn.cursor()
    # Only the *financial_metrics* table clashes with the original generator.
    # We also drop *financial_metric_values* because it depends on the former.
    cur.execute("DROP TABLE IF EXISTS financial_metric_values;")
    cur.execute("DROP TABLE IF EXISTS financial_metrics;")
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    drop_conflicting_tables(conn)
    cur = conn.cursor()
    for ddl in SCHEMA_SPEC:
        cur.execute(ddl)
    conn.commit()


def insert_reference_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Programmes
    for name, descr in PROGRAMMES:
        cur.execute(
            "INSERT OR IGNORE INTO restructuring_programs (program_name, description) VALUES (?, ?);",
            (name, descr),
        )

    # Categories
    for cat in CATEGORIES:
        cur.execute(
            "INSERT OR IGNORE INTO cost_categories (category_name) VALUES (?);",
            (cat,),
        )

    # Financial metric catalogue
    for metric in METRICS:
        cur.execute(
            "INSERT OR IGNORE INTO financial_metrics (metric_name) VALUES (?);",
            (metric,),
        )

    conn.commit()


def seed_financial_metrics(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Build lookup dict metric_name -> metric_id
    cur.execute("SELECT metric_id, metric_name FROM financial_metrics;")
    metric_lookup = {name: mid for mid, name in cur.fetchall()}

    rows = [
        (2008, "diluted_earnings_per_share", 0.75),  # key value needed for answer
        (2009, "diluted_earnings_per_share", round(_RANDOM.uniform(0.6, 1.0), 2)),
        (2010, "diluted_earnings_per_share", round(_RANDOM.uniform(0.6, 1.0), 2)),
        # noisy extra metrics
        (2008, "operating_income", round(_RANDOM.uniform(500, 800), 1)),
        (2009, "operating_income", round(_RANDOM.uniform(500, 800), 1)),
        (2010, "operating_income", round(_RANDOM.uniform(500, 800), 1)),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO financial_metric_values (year, metric_id, value) VALUES (?, ?, ?);",
        [(yr, metric_lookup[m_name], val) for yr, m_name, val in rows],
    )
    conn.commit()


def seed_restructuring_charges(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Lookups
    cur.execute("SELECT program_id, program_name FROM restructuring_programs;")
    programs = {name: pid for pid, name in cur.fetchall()}

    cur.execute("SELECT category_id, category_name FROM cost_categories;")
    cats = {name: cid for cid, name in cur.fetchall()}

    rows = []

    # Populate Allied Integration programme with *true* numbers split across categories
    allied_id = programs["Allied Integration"]
    for yr, total in TARGET_CHARGES.items():
        for cat_name, amt in zip(CATEGORIES, split_amount(total, len(CATEGORIES))):
            rows.append((allied_id, yr, cats[cat_name], amt))

    # Add distracting data for Legacy Closure programme
    legacy_id = programs["Legacy Closure"]
    for yr in (2008, 2009, 2010):
        for cat_name, amt in zip(CATEGORIES, split_amount(_RANDOM.uniform(5, 20), len(CATEGORIES))):
            rows.append((legacy_id, yr, cats[cat_name], amt))

    cur.executemany(
        """
        INSERT OR REPLACE INTO restructuring_charges
            (program_id, fiscal_year, category_id, amount_million)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()

###############################################################################
# Entry-point
###############################################################################

def main(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_reference_data(conn)
        seed_financial_metrics(conn)
        seed_restructuring_charges(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()
    main(args.output)
