import argparse
import sqlite3
import os
import random
from typing import List, Tuple


###############################################
# Utility helpers
###############################################

def _ensure_dir(db_path: str):
    directory = os.path.dirname(os.path.abspath(db_path))
    if directory:
        os.makedirs(directory, exist_ok=True)


def _connect(db_path: str) -> sqlite3.Connection:
    _ensure_dir(db_path)
    return sqlite3.connect(db_path)


###############################################
# Schema creation
###############################################

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table that stores the high-level clause information.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS clauses (
            clause_id TEXT PRIMARY KEY,
            effect_type TEXT CHECK(effect_type IN ('increased','decreased')),
            description TEXT
        );
        """
    )

    # Table that stores INDIVIDUAL numeric figures for each clause.
    # Every row corresponds to one metric for one clause.  This makes
    # querying a little more involved than a single wide table and
    # therefore increases the reasoning complexity.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_figures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            clause_id TEXT NOT NULL,
            metric TEXT NOT NULL,              -- e.g. 'before_tax', 'after_tax', 'per_share'
            amount REAL NOT NULL,

            FOREIGN KEY(clause_id) REFERENCES clauses(clause_id)
        );
        """
    )

    # An additional, completely irrelevant table that mimics other MD&A
    # data (it is never used to answer the current question but serves
    # as a distraction for the agent and increases DB size/complexity).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS macroeconomic_outlook (
            year INTEGER,
            gdp_growth REAL,
            inflation REAL,
            notes TEXT,
            PRIMARY KEY(year)
        );
        """
    )

    conn.commit()


###############################################
# Data population
###############################################

def _insert_clause_data(conn: sqlite3.Connection):
    """Populate the core data that is needed to recover the answer as
    well as a handful of irrelevant / decoy rows."""

    clause_rows: List[Tuple[str, str, str]] = [
        (
            "a",
            "increased",
            "Combined items increased earnings from continuing operations.",
        ),
        (
            "b",
            "decreased",
            "Combined items decreased earnings, scenario footnote b.",
        ),
        (
            "c",
            "decreased",
            "Combined items decreased earnings, scenario footnote c.",
        ),
        (
            "d",
            "decreased",
            "Combined items decreased earnings, scenario footnote d.",
        ),
        (
            "e",
            "decreased",
            "Combined items decreased earnings, scenario footnote e.",
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO clauses (clause_id, effect_type, description) VALUES (?,?,?);",
        clause_rows,
    )

    # Figures required for the answer – clause **a**.
    figure_rows: List[Tuple[str, str, float]] = [
        ("a", "before_tax", 173.0),
        ("a", "after_tax", 113.0),
        ("a", "per_share", 0.25),
        # Extra irrelevant metrics for clause a
        ("a", "share_count", 450.0),
    ]

    # Populate other clauses with realistic-looking but irrelevant data
    decoy_metrics = [
        ("before_tax", (100.0, 1500.0)),
        ("after_tax", (60.0, 900.0)),
        ("per_share", (0.10, 1.50)),
    ]

    for clause_id in ["b", "c", "d", "e"]:
        for metric, (lo, hi) in decoy_metrics:
            val = round(random.uniform(lo, hi), 2)
            figure_rows.append((clause_id, metric, val))

    cur.executemany(
        "INSERT INTO financial_figures (clause_id, metric, amount) VALUES (?,?,?);",
        figure_rows,
    )

    # Populate irrelevant macroeconomic outlook data for multiple years
    macro_rows = [
        (year, round(random.uniform(1.0, 4.0), 1), round(random.uniform(1.0, 3.5), 1), "synthetic")
        for year in range(2000, 2010)
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO macroeconomic_outlook (year, gdp_growth, inflation, notes) VALUES (?,?,?,?);",
        macro_rows,
    )

    conn.commit()


###############################################
# Entrypoint
###############################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an AUGMENTED synthetic finance database with additional complexity."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB.",
    )
    args = parser.parse_args()

    conn = _connect(args.output)
    try:
        _create_schema(conn)
        _insert_clause_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
