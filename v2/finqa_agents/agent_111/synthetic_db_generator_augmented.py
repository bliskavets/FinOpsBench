import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic DB generator
--------------------------------
We enrich the minimal database created in the earlier step with a more
realistic (and therefore harder to navigate) relational structure.  The core
numbers needed for the task remain *reachable*, but now they are buried behind
several indirections and a fair amount of irrelevant-but-plausible noise.

Schema overview
===============
1. regions
   id   INTEGER  PK
   code TEXT     UNIQUE  – short identifier (e.g., "US", "NON_US", "TOTAL")
   description TEXT      – human-friendly description

2. metrics
   id   INTEGER  PK
   name TEXT     UNIQUE  – e.g., "avg_short_duration_advances"

3. financial_data
   id         INTEGER PK
   region_id  INTEGER FK → regions(id)
   metric_id  INTEGER FK → metrics(id)
   year       INTEGER
   value_mn   REAL      – value in millions

Extra complexity
----------------
• Additional regions (EU, APAC) with distracting data
• Additional metrics (avg_long_duration_advances) with distracting data
• Extra years before/after the period of interest
• Composite PK is *not* used, forcing agents to join & filter correctly
"""

# ---------------------------------------------------------------------------
# Synthetic source data – only the *essential* facts are correct.  Everything
# else is filler intended to misdirect less-robust reasoning chains.
# ---------------------------------------------------------------------------

ESSENTIAL_DATA = [
    # region_code, year, value (in millions)  – metric: avg_short_duration_advances
    ("US",      2011, 1994),
    ("US",      2012, 1972),
    ("US",      2013, 2356),

    ("NON_US",  2011, 1585),
    ("NON_US",  2012, 1393),
    ("NON_US",  2013, 1393),

    ("TOTAL",   2011, 3579),
    ("TOTAL",   2012, 3365),
    ("TOTAL",   2013, 3749),
]

# Some random noisy rows for short-duration advances outside the three-year
# window (to increase table size and potential distraction).
NOISE_YEARS = [2009, 2010, 2014, 2015]
NOISE_REGIONS = ["US", "NON_US", "EU", "APAC", "TOTAL"]

# Additional metric with bogus/random values (long-duration advances)
LONG_DURATION_REGIONS = ["US", "NON_US", "EU", "APAC", "TOTAL"]
LONG_DURATION_YEARS = [2010, 2011, 2012, 2013, 2014]


def build_db(path: Path):
    """Create (or recreate) the SQLite DB at *path* with the augmented schema."""
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # --------------------------------------------------------------------
    # Schema creation
    # --------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE regions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financial_data (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id  INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value_mn   REAL    NOT NULL,
            FOREIGN KEY (region_id) REFERENCES regions(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    # --------------------------------------------------------------------
    # Populate lookup tables (regions, metrics)
    # --------------------------------------------------------------------
    all_region_codes = {row[0] for row in ESSENTIAL_DATA} | set(NOISE_REGIONS) | set(LONG_DURATION_REGIONS)
    region_rows = sorted((code, f"Region {code}") for code in all_region_codes)
    cur.executemany("INSERT INTO regions (code, description) VALUES (?, ?);", region_rows)

    metric_names = ["avg_short_duration_advances", "avg_long_duration_advances"]
    cur.executemany("INSERT INTO metrics (name) VALUES (?);", [(m,) for m in metric_names])

    # --------------------------------------------------------------------
    # Helper maps for FK resolution
    # --------------------------------------------------------------------
    cur.execute("SELECT id, code FROM regions;")
    region_id_map = {code: rid for rid, code in cur.fetchall()}
    cur.execute("SELECT id, name FROM metrics;")
    metric_id_map = {name: mid for mid, name in cur.fetchall()}

    # --------------------------------------------------------------------
    # Insert essential data for the *short-duration* metric
    # --------------------------------------------------------------------
    short_metric_id = metric_id_map["avg_short_duration_advances"]
    short_rows = [
        (region_id_map[code], short_metric_id, year, value)
        for code, year, value in ESSENTIAL_DATA
    ]
    cur.executemany(
        "INSERT INTO financial_data (region_id, metric_id, year, value_mn) VALUES (?, ?, ?, ?);",
        short_rows,
    )

    # --------------------------------------------------------------------
    # Insert NOISE rows for the same metric across other years/regions
    # --------------------------------------------------------------------
    import random
    random.seed(42)
    noise_short_rows = []
    for code in NOISE_REGIONS:
        for year in NOISE_YEARS:
            # Skip if this row would duplicate an essential row
            if (code, year) in {(c, y) for c, y, _ in ESSENTIAL_DATA}:
                continue
            value = random.uniform(1000, 4000)
            noise_short_rows.append((region_id_map[code], short_metric_id, year, value))
    cur.executemany(
        "INSERT INTO financial_data (region_id, metric_id, year, value_mn) VALUES (?, ?, ?, ?);",
        noise_short_rows,
    )

    # --------------------------------------------------------------------
    # Insert rows for the *long-duration* metric (purely distractive)
    # --------------------------------------------------------------------
    long_metric_id = metric_id_map["avg_long_duration_advances"]
    long_rows = []
    for code in LONG_DURATION_REGIONS:
        for year in LONG_DURATION_YEARS:
            value = random.uniform(2000, 8000)
            long_rows.append((region_id_map[code], long_metric_id, year, value))
    cur.executemany(
        "INSERT INTO financial_data (region_id, metric_id, year, value_mn) VALUES (?, ?, ?, ?);",
        long_rows,
    )

    conn.commit()
    conn.close()


def main(db_path: str):
    build_db(Path(db_path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
