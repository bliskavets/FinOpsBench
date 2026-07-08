import argparse
import os
import sqlite3
from datetime import datetime


"""
This augmented DB generator makes the environment harder by:

1. Normalising the original single‐table model into a small star-schema.
2. Adding several additional business lines and multiple reporting dates
   (2014-12-31, 2015-12-31, 2016-12-31).  Only the 2015-12-31 rows are
   relevant for the target question.
3. Splitting metrics so that vehicle counts and average ages live in a
   separate table (metric_type = "num_vehicles" / "avg_age").  Agents
   must therefore query two tables – or at least filter on metric_type –
   to obtain the count.
4. Introducing extra, potentially confusing metrics (e.g. CO₂ emissions)
   that are **not** needed to solve the task.
"""

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS business_line (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS fleet_metric (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            business_line_id INTEGER NOT NULL,
            metric_date      TEXT    NOT NULL,  -- stored as ISO date string YYYY-MM-DD
            metric_type      TEXT    NOT NULL,  -- e.g. num_vehicles, avg_age, co2_kg
            metric_value     REAL    NOT NULL,
            FOREIGN KEY (business_line_id) REFERENCES business_line(id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _insert_business_lines(conn: sqlite3.Connection) -> dict:
    """Insert a fixed set of business lines.

    Returns a mapping {name: id} for quick reference when inserting
    metrics.
    """
    lines = [
        "residential",
        "small-container commercial",
        "large-container industrial",
        "hazardous waste",             # decoy
        "recycling services",          # decoy
        "total"                         # aggregate row (decoy)
    ]
    cur = conn.executemany(
        "INSERT OR IGNORE INTO business_line (name) VALUES (?);",
        ((name,) for name in lines)
    )
    conn.commit()

    cursor = conn.execute("SELECT id, name FROM business_line;")
    return {name: bid for bid, name in cursor.fetchall()}


def _insert_metrics(conn: sqlite3.Connection, bl_ids: dict):
    """Populate the fleet_metric table with synthetic data."""
    rows = []

    # Helper to append rows succinctly
    def add(bl_name: str, date: str, metric_type: str, value: float):
        rows.append((bl_ids[bl_name], date, metric_type, value))

    # --- Core data required for the task (2015-12-31) ---
    add("residential",                "2015-12-31", "num_vehicles", 7200)
    add("residential",                "2015-12-31", "avg_age",      7.0)

    add("large-container industrial", "2015-12-31", "num_vehicles", 4000)
    add("large-container industrial", "2015-12-31", "avg_age",      9.0)

    # Include other lines for completeness
    add("small-container commercial", "2015-12-31", "num_vehicles", 4400)
    add("small-container commercial", "2015-12-31", "avg_age",      7.0)

    add("total",                      "2015-12-31", "num_vehicles", 15600)
    add("total",                      "2015-12-31", "avg_age",      7.5)

    # --- Decoy dates (2014 & 2016) with randomish numbers ---
    for year, res_cnt, ind_cnt in [
        ("2014-12-31", 6800, 3800),
        ("2016-12-31", 7500, 4200),
    ]:
        add("residential",                year, "num_vehicles", res_cnt)
        add("large-container industrial", year, "num_vehicles", ind_cnt)
        add("residential",                year, "avg_age",      6.8 if year.startswith("2014") else 7.2)
        add("large-container industrial", year, "avg_age",      8.8 if year.startswith("2014") else 9.1)

    # Extra, irrelevant metric type to mislead
    add("residential",                "2015-12-31", "co2_kg", 123456)
    add("large-container industrial", "2015-12-31", "co2_kg", 98765)

    # Persist to DB
    conn.executemany(
        """
        INSERT INTO fleet_metric (business_line_id, metric_date, metric_type, metric_value)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB for fleet statistics.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure a clean slate each time the generator runs
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        bl_ids = _insert_business_lines(conn)
        _insert_metrics(conn, bl_ids)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
