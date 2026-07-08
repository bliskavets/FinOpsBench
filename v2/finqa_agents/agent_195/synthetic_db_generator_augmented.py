import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Helper data for populating the database
# -----------------------------------------------------------------------------
PERIODS: List[Tuple[str]] = [
    ("2008-12-31",),
    ("2009-12-31",),
    ("2010-12-31",),  # <- the period we finally care about
    ("2011-12-31",),
]

NOL_CATEGORIES: List[Tuple[str]] = [
    ("federal",),
    ("state",),
    ("combined",),  # combined = federal + state, the figure referred to in text
]

# (period_iso, category_name, amount_in_billions)
NOL_CATEGORY_AMOUNTS: List[Tuple[str, str, float]] = [
    ("2008-12-31", "combined", 1.10),
    ("2009-12-31", "combined", 1.15),
    ("2010-12-31", "combined", 1.20),  # <- total we need for answer (1.2B)
    ("2011-12-31", "combined", 1.25),
    # Add some distractors for the agent.
    ("2010-12-31", "federal", 0.90),
    ("2010-12-31", "state", 0.30),
]

# Per-period fine-grained breakdown rows.
# description values are intentionally diverse to provide additional complexity.
# (period_iso, description, amount_in_billions)
NOL_BREAKDOWN_ROWS: List[Tuple[str, str, float]] = [
    ("2008-12-31", "stock_option_losses", 0.25),
    ("2009-12-31", "stock_option_losses", 0.28),
    ("2010-12-31", "stock_option_losses", 0.30),  # <- part we need
    ("2011-12-31", "stock_option_losses", 0.32),
    # Irrelevant breakdowns to confuse the model
    ("2010-12-31", "foreign_losses", 0.10),
    ("2010-12-31", "goodwill_impairment", 0.05),
]


# -----------------------------------------------------------------------------
# Schema creation helpers
# -----------------------------------------------------------------------------
SCHEMA_SQL = [
    # Period table
    """
    CREATE TABLE IF NOT EXISTS reporting_period (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        as_of_date TEXT UNIQUE NOT NULL   -- ISO date string (YYYY-MM-DD)
    );
    """,
    # Category table – enumerates the different classifications of NOL
    """
    CREATE TABLE IF NOT EXISTS nol_category (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL         -- e.g. federal / state / combined
    );
    """,
    # Aggregate amounts for each category per period
    """
    CREATE TABLE IF NOT EXISTS nol_amount (
        period_id   INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        amount_billion REAL NOT NULL,
        FOREIGN KEY(period_id)   REFERENCES reporting_period(id),
        FOREIGN KEY(category_id) REFERENCES nol_category(id),
        UNIQUE (period_id, category_id)
    );
    """,
    # Fine-grained breakdown table (multiple rows per period)
    """
    CREATE TABLE IF NOT EXISTS nol_breakdown (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        period_id INTEGER NOT NULL,
        description TEXT NOT NULL,        -- free text description
        amount_billion REAL NOT NULL,
        FOREIGN KEY(period_id) REFERENCES reporting_period(id)
    );
    """,
]


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    for sql in SCHEMA_SQL:
        cur.execute(sql)
    conn.commit()


def _insert_periods(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO reporting_period(as_of_date) VALUES (?);", PERIODS)
    conn.commit()


def _insert_categories(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO nol_category(name) VALUES (?);", NOL_CATEGORIES)
    conn.commit()


def _lookup_id(conn: sqlite3.Connection, table: str, key_col: str, key_val: str) -> int:
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM {table} WHERE {key_col} = ?;", (key_val,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Could not find id in {table} where {key_col}={key_val}")
    return int(row[0])


def _insert_category_amounts(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    for period_iso, category_name, amt in NOL_CATEGORY_AMOUNTS:
        period_id = _lookup_id(conn, "reporting_period", "as_of_date", period_iso)
        category_id = _lookup_id(conn, "nol_category", "name", category_name)
        cur.execute(
            "INSERT OR REPLACE INTO nol_amount(period_id, category_id, amount_billion) VALUES (?, ?, ?);",
            (period_id, category_id, amt),
        )
    conn.commit()


def _insert_breakdown_rows(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    for period_iso, desc, amt in NOL_BREAKDOWN_ROWS:
        period_id = _lookup_id(conn, "reporting_period", "as_of_date", period_iso)
        cur.execute(
            "INSERT INTO nol_breakdown(period_id, description, amount_billion) VALUES (?, ?, ?);",
            (period_id, desc, amt),
        )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    _insert_periods(conn)
    _insert_categories(conn)
    _insert_category_amounts(conn)
    _insert_breakdown_rows(conn)


# -----------------------------------------------------------------------------
# Main entry-point
# -----------------------------------------------------------------------------

def main(output_path: str = "synthetic_finance.db") -> None:
    # Ensure directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite DB will be stored",
    )
    args = parser.parse_args()
    main(args.output)
