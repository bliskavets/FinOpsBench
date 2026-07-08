import argparse
import os
import random
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic DB Generator (Augmented Version)
# ---------------------------------------------------------------------------
# This script builds a significantly richer schema than the minimal version.
# The goal is to make the retrieval path longer and less obvious while still
# preserving the information required to compute the percentage change in
# NET SALES between 2003 and 2004.
# ---------------------------------------------------------------------------


# ----------------------------- Helper Functions -----------------------------

def _exec_script(cur: sqlite3.Cursor, script: str):
    """Execute a multi-statement SQL script (helper for readability)."""
    cur.executescript(script)


def _create_schema(cur: sqlite3.Cursor):
    """Create all tables required for the augmented environment."""

    schema_sql = """
    DROP TABLE IF EXISTS fiscal_years;
    DROP TABLE IF EXISTS financial_metrics;
    DROP TABLE IF EXISTS income_statement_values;
    DROP TABLE IF EXISTS segments;
    DROP TABLE IF EXISTS segment_sales;
    DROP TABLE IF EXISTS value_adjustments;

    CREATE TABLE fiscal_years (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        year          INTEGER UNIQUE NOT NULL,
        reporting_ccy TEXT           NOT NULL DEFAULT 'USD'
    );

    CREATE TABLE financial_metrics (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        metric_name TEXT UNIQUE NOT NULL,
        category    TEXT           NOT NULL
    );

    -- Fact table linking years & metrics to numeric value
    CREATE TABLE income_statement_values (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year_id INTEGER NOT NULL,
        metric_id      INTEGER NOT NULL,
        value          REAL    NOT NULL,
        FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
        FOREIGN KEY (metric_id)      REFERENCES financial_metrics(id),
        UNIQUE (fiscal_year_id, metric_id)
    );

    -- Extra tables that are *not* needed for the correct answer but add noise
    CREATE TABLE segments (
        id   INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    );

    CREATE TABLE segment_sales (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        segment_id      INTEGER NOT NULL,
        fiscal_year_id  INTEGER NOT NULL,
        sales_value     REAL    NOT NULL,
        FOREIGN KEY (segment_id)     REFERENCES segments(id),
        FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
        UNIQUE (segment_id, fiscal_year_id)
    );

    -- Potential adjustments to values (again, not required for the task)
    CREATE TABLE value_adjustments (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        value_id      INTEGER NOT NULL,   -- FK into income_statement_values
        adj_type      TEXT    NOT NULL,
        adj_amount    REAL    NOT NULL,
        FOREIGN KEY (value_id) REFERENCES income_statement_values(id)
    );
    """

    _exec_script(cur, schema_sql)


# ----------------------------- Data Population ------------------------------

def _populate_reference_tables(cur: sqlite3.Cursor):
    """Fill helper tables (fiscal_years, financial_metrics, segments)."""

    years = [2001, 2002, 2003, 2004, 2005]
    cur.executemany("INSERT INTO fiscal_years (year) VALUES (?)", [(y,) for y in years])

    metrics: List[Tuple[str, str]] = [
        ("net sales", "revenue"),
        ("cost of goods sold", "expense"),
        ("sg&a", "expense"),
        ("operating income", "profit"),
        ("interest expense", "expense"),
        ("net income", "profit"),
    ]
    cur.executemany("INSERT INTO financial_metrics (metric_name, category) VALUES (?, ?)", metrics)

    # Add 3 segments for noise
    segments = [("North America",), ("Europe",), ("Asia-Pacific",)]
    cur.executemany("INSERT INTO segments (name) VALUES (?)", segments)


def _populate_income_statement(cur: sqlite3.Cursor):
    """Insert synthetic values for all metrics & years.

    Only the *true* net sales for 2003/2004 are fixed to the correct numbers;
    every other value is a random but plausible figure (to distract agents).
    """

    # Fetch lookup maps from names/year to IDs
    cur.execute("SELECT id, year FROM fiscal_years")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, metric_name FROM financial_metrics")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    rng = random.Random(42)  # deterministic random numbers for reproducibility

    for year in year_id_map:
        for metric in metric_id_map:
            # Default: generate a random figure between 50 and 2500 million
            value = round(rng.uniform(50, 2500), 1)

            # Override with the *true* figures that are necessary
            if metric == "net sales" and year == 2003:
                value = 1735.5
            if metric == "net sales" and year == 2004:
                value = 1890.1

            cur.execute(
                """
                INSERT INTO income_statement_values (fiscal_year_id, metric_id, value)
                VALUES (?, ?, ?)
                """,
                (year_id_map[year], metric_id_map[metric], value),
            )


def _populate_segment_sales(cur: sqlite3.Cursor):
    """Add random segment-level sales (noise only)."""
    rng = random.Random(7)

    # Pre-fetch look-ups
    cur.execute("SELECT id, year FROM fiscal_years")
    fiscal_ids = [row for row in cur.fetchall()]  # list of (id, year)

    cur.execute("SELECT id FROM segments")
    segment_ids = [row[0] for row in cur.fetchall()]

    rows_to_insert = []
    for seg_id in segment_ids:
        for fiscal_id, _year in fiscal_ids:
            sales = round(rng.uniform(100, 800), 1)
            rows_to_insert.append((seg_id, fiscal_id, sales))

    cur.executemany(
        """
        INSERT INTO segment_sales (segment_id, fiscal_year_id, sales_value)
        VALUES (?, ?, ?)
        """,
        rows_to_insert,
    )


# ----------------------------- Entrypoint -----------------------------------

def create_augmented_db(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_reference_tables(cur)
    _populate_income_statement(cur)
    _populate_segment_sales(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance sqlite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
