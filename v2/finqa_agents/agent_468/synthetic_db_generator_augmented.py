import argparse
import sqlite3
from pathlib import Path
import random

"""
This augmented DB generator makes the data-model intentionally more
normalized and populated with noise so that the path to the correct
information requires several joins / filter operations.

Schema (all primary/foreign keys are INTEGER):
  1. region                (region_id PK, region_name)
  2. metric                (metric_id PK, metric_name)
  3. calendar_year         (year_id  PK, fiscal_year)
  4. production_metric_val (year_id  FK -> calendar_year,
                            metric_id FK -> metric,
                            region_id FK -> region,
                            value     INTEGER,
                            PRIMARY KEY(year_id, metric_id, region_id))

Only a single combination of (metric_name == "sour_pct", region_name == "US")
is actually relevant to the question, but we additionally inject many
other rows to increase search-space complexity.
"""

def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing tables if they are present (idempotency).
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS production_metric_val;
        DROP TABLE IF EXISTS calendar_year;
        DROP TABLE IF EXISTS metric;
        DROP TABLE IF EXISTS region;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE region (
            region_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            region_name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metric (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE calendar_year (
            year_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE production_metric_val (
            year_id   INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            region_id INTEGER NOT NULL,
            value     INTEGER  NOT NULL,
            PRIMARY KEY (year_id, metric_id, region_id),
            FOREIGN KEY(year_id)   REFERENCES calendar_year(year_id),
            FOREIGN KEY(metric_id) REFERENCES metric(metric_id),
            FOREIGN KEY(region_id) REFERENCES region(region_id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables (region, metric, calendar_year)
    # ------------------------------------------------------------------
    regions = ["US", "Canada", "Middle East", "Europe"]
    metrics = ["sour_pct", "sweet_pct", "ngl_pct", "operating_cost"]
    years   = [2010, 2011, 2012, 2013]

    cur.executemany("INSERT INTO region(region_name) VALUES (?)", [(r,) for r in regions])
    cur.executemany("INSERT INTO metric(metric_name) VALUES (?)", [(m,) for m in metrics])
    cur.executemany("INSERT INTO calendar_year(fiscal_year) VALUES (?)", [(y,) for y in years])

    # Helper maps for FK resolution
    cur.execute("SELECT region_id, region_name FROM region");  region_map  = {name: rid for rid, name in cur.fetchall()}
    cur.execute("SELECT metric_id, metric_name FROM metric");  metric_map  = {name: mid for mid, name in cur.fetchall()}
    cur.execute("SELECT year_id, fiscal_year FROM calendar_year"); year_map  = {yr: yid for yid, yr in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert data rows.
    #   – The *true* rows that matter (US, sour_pct, years 2010-2012)
    #   – A bunch of irrelevant/noise rows to mislead heuristic agents
    # ------------------------------------------------------------------
    true_rows = [
        (year_map[2010], metric_map["sour_pct"], region_map["US"], 68),
        (year_map[2011], metric_map["sour_pct"], region_map["US"], 58),
        (year_map[2012], metric_map["sour_pct"], region_map["US"], 37),
    ]

    # Generate random but plausible noise for every other (metric, region, year)
    noise_rows = []
    rng = random.Random(42)  # deterministic noise
    for yr in years:
        for reg in regions:
            for met in metrics:
                if (yr, met, reg) in [
                    (2010, "sour_pct", "US"),
                    (2011, "sour_pct", "US"),
                    (2012, "sour_pct", "US"),
                ]:
                    continue  # already handled as true rows
                value = rng.randint(5, 90)
                noise_rows.append(
                    (year_map[yr], metric_map[met], region_map[reg], value)
                )

    cur.executemany(
        "INSERT INTO production_metric_val(year_id, metric_id, region_id, value) VALUES (?, ?, ?, ?)",
        true_rows + noise_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination SQLite file")
    args = parser.parse_args()

    db_file = Path(args.output).resolve()
    # Ensure parent directory exists
    db_file.parent.mkdir(parents=True, exist_ok=True)
    create_augmented_db(db_file)
