import argparse
import os
import sqlite3
import sys
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper-level utilities
# ---------------------------------------------------------------------------

def _connect(db_path: str) -> sqlite3.Connection:
    """Return a SQLite connection (creating the file if needed)."""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        return sqlite3.connect(db_path)
    except sqlite3.Error as exc:
        print(f"[synthetic_db_generator_augmented] Unable to open DB: {exc}", file=sys.stderr)
        sys.exit(1)


def _execute_many(conn: sqlite3.Connection, sql: str, rows: List[Tuple]):
    cur = conn.cursor()
    cur.executemany(sql, rows)
    conn.commit()


# ---------------------------------------------------------------------------
# Schema definition (augmented – more tables, relationships & distractors)
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # -- Primary table holding unique metric definitions
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            official_name TEXT    NOT NULL UNIQUE,
            category      TEXT    NOT NULL -- e.g., Working-Capital, Profitability, etc.
        );
        """
    )

    # -- Secondary table mapping *many* aliases ⇢ one metric_id
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_aliases (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL,
            alias      TEXT    NOT NULL UNIQUE,
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    # -- Actual yearly values for each metric
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            value      REAL    NOT NULL,
            UNIQUE(metric_id, fiscal_year),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    # Additional *noise* table that is irrelevant for the task but increases
    # schema complexity.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commentary (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            analyst_note TEXT NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data seeding (includes both required facts & distractors)
# ---------------------------------------------------------------------------

def _seed_metrics(conn: sqlite3.Connection) -> dict:
    """Insert metric definitions & return mapping {name -> id}."""
    metrics_to_insert = [
        ("Days of Sales Outstanding", "Working-Capital"),
        ("Days of Supply in Inventory", "Working-Capital"),
        ("Days of Purchases Outstanding", "Working-Capital"),
        ("Cash Conversion Cycle", "Working-Capital"),
        ("Operating Cash Flow", "Cash-Flow"),
        ("Free Cash Flow", "Cash-Flow"),
    ]

    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO metrics (official_name, category) VALUES (?, ?);", metrics_to_insert)
    conn.commit()

    # Fetch back the ids
    cur.execute("SELECT id, official_name FROM metrics;")
    return {name: mid for (mid, name) in cur.fetchall()}


def _seed_aliases(conn: sqlite3.Connection, metric_ids: dict):
    aliases = [
        # DSO
        (metric_ids["Days of Sales Outstanding"], "DSO"),
        (metric_ids["Days of Sales Outstanding"], "Days of Sales Outstanding"),
        (metric_ids["Days of Sales Outstanding"], "Sales-Outstanding-Days"),

        # DIO
        (metric_ids["Days of Supply in Inventory"], "DIO"),
        (metric_ids["Days of Supply in Inventory"], "Days of Supply in Inventory"),

        # DPO
        (metric_ids["Days of Purchases Outstanding"], "DPO"),
        (metric_ids["Days of Purchases Outstanding"], "Days of Purchases Outstanding"),

        # CCC
        (metric_ids["Cash Conversion Cycle"], "CCC"),
        (metric_ids["Cash Conversion Cycle"], "Cash Conversion Cycle"),
    ]
    _execute_many(conn, "INSERT OR IGNORE INTO metric_aliases (metric_id, alias) VALUES (?, ?);", aliases)


def _seed_values(conn: sqlite3.Connection, metric_ids: dict):
    # For readability build up list then bulk insert.
    rows = []

    # --- Required values for the question (DSO 2014 & 2015) ---
    rows.extend(
        [
            (metric_ids["Days of Sales Outstanding"], 2013, 44),
            (metric_ids["Days of Sales Outstanding"], 2014, 42),
            (metric_ids["Days of Sales Outstanding"], 2015, 48),
            (metric_ids["Days of Sales Outstanding"], 2016, 50),  # extra noise year
        ]
    )

    # --- Distractor metrics & years ---
    for year, dio, dpo, ccc in [
        (2013, 14, -35, 23),
        (2014, 13, -34, 21),
        (2015, 13, -40, 21),
        (2016, 14, -38, 20),
    ]:
        rows.append((metric_ids["Days of Supply in Inventory"], year, dio))
        rows.append((metric_ids["Days of Purchases Outstanding"], year, dpo))
        rows.append((metric_ids["Cash Conversion Cycle"], year, ccc))

    # A couple of cash-flow metrics (further noise)
    for year, ocf, fcf in [
        (2014, 720.5, 310.2),
        (2015, 690.0, 295.1),
    ]:
        rows.append((metric_ids["Operating Cash Flow"], year, ocf))
        rows.append((metric_ids["Free Cash Flow"], year, fcf))

    _execute_many(
        conn,
        "INSERT OR REPLACE INTO metric_values (metric_id, fiscal_year, value) VALUES (?, ?, ?);",
        rows,
    )


def _seed_commentary(conn: sqlite3.Connection, metric_ids: dict):
    # Not used for the solution; purely decorative.
    commentary_rows = [
        (metric_ids["Days of Sales Outstanding"], 2015, "Higher public-segment sales led to longer collection periods."),
        (metric_ids["Days of Supply in Inventory"], 2014, "Favorable timing of inventory receipts.") ,
    ]
    _execute_many(
        conn,
        "INSERT INTO commentary (metric_id, fiscal_year, analyst_note) VALUES (?, ?, ?);",
        commentary_rows,
    )


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    conn = _connect(db_path)
    try:
        _create_schema(conn)
        metric_ids = _seed_metrics(conn)
        _seed_aliases(conn, metric_ids)
        _seed_values(conn, metric_ids)
        _seed_commentary(conn, metric_ids)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Entry-point CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance database (SQLite) to model multiple financial metrics and aliases."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)
