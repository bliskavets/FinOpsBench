import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This version builds a *richer* SQLite schema than the minimal generator
(shipped earlier as `synthetic_db_generator.py`).  The goal is to introduce
additional structure and noise so that an agent has to perform multiple hops
and make correct choices in order to arrive at the figures required to answer

    "What is the net income margin for 2015?"

Schema (ER-style):
    reports   (report_id PK, year, report_type TEXT)
        ↑ 1-to-many
    metrics   (metric_id PK, report_id FK, name TEXT, value REAL)

Multiple report versions ("audited", "proforma", "forecast") are stored for
*each* year.  Only the "proforma" version contains the values that correspond
exactly to the scenario’s markdown table.  Other versions hold deliberately
slightly-different figures designed to throw off greedy heuristics.

Rows are inserted for 2014-2016 so that simple "latest" or "MAX(year)" tricks
are insufficient.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Hard-coded ground-truth values coming directly from the scenario.
# ---------------------------------------------------------------------------
TRUE_METRICS_2015 = {
    "net_sales": 45366.0,
    "net_earnings": 3534.0,
    # additional filler metrics (not needed for the answer)
    "gross_profit": 10873.0,
    "operating_income": 6120.0,
}

TRUE_METRICS_2014 = {
    "net_sales": 47369.0,
    "net_earnings": 3475.0,
    "gross_profit": 11200.0,
    "operating_income": 5980.0,
}

# Helper to fabricate noisy (but plausible) fake figures for the other report
# types ("audited", "forecast", extra years …).

def _perturb(value: float, pct: float = 5.0) -> float:
    """Return *value* disturbed randomly ±pct % (uniform)."""
    delta = value * pct / 100.0
    return round(value + random.uniform(-delta, delta), 2)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (
            report_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            report_type TEXT    NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id  INTEGER NOT NULL REFERENCES reports(report_id) ON DELETE CASCADE,
            name       TEXT    NOT NULL,
            value      REAL    NOT NULL
        );
        """
    )
    conn.commit()


def insert_report(conn: sqlite3.Connection, year: int, report_type: str, metric_dict: dict):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO reports (year, report_type) VALUES (?, ?);",
        (year, report_type),
    )
    report_id = cur.lastrowid
    cur.executemany(
        "INSERT INTO metrics (report_id, name, value) VALUES (?, ?, ?);",
        [(report_id, k, v) for k, v in metric_dict.items()],
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # --- Insert the *proforma* (ground truth) reports first --------------
    insert_report(conn, 2015, "proforma", TRUE_METRICS_2015)
    insert_report(conn, 2014, "proforma", TRUE_METRICS_2014)

    # --- Insert *audited* & *forecast* variants with perturbed numbers ----
    for yr, truth in [(2015, TRUE_METRICS_2015), (2014, TRUE_METRICS_2014)]:
        audited_metrics = {k: _perturb(v, pct=3.0) for k, v in truth.items()}
        forecast_metrics = {k: _perturb(v, pct=7.0) for k, v in truth.items()}
        insert_report(conn, yr, "audited", audited_metrics)
        insert_report(conn, yr, "forecast", forecast_metrics)

    # --- Add a completely irrelevant future year (2016) ------------------
    bogus_2016 = {k: _perturb(v * 1.04, pct=10.0) for k, v in TRUE_METRICS_2015.items()}
    insert_report(conn, 2016, "forecast", bogus_2016)


def generate_database(output_path: str):
    # Ensure parent directory exists & start fresh
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Build the augmented synthetic finance DB.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="SQLite file to create")
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
