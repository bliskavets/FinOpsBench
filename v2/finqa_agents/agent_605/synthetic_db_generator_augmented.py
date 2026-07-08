import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Augmented Synthetic Finance Database Generator
# ---------------------------------------------------------------------------
# This version introduces a significantly richer schema and a large amount of
# *irrelevant* data in order to increase the search-space an agent must explore
# before it can locate the three values that matter for the final answer.
# ---------------------------------------------------------------------------
# Schema
# ======
# 1. regions
#    id           INTEGER PRIMARY KEY AUTOINCREMENT
#    name         TEXT UNIQUE              -- canonical region / country name
#    group_name   TEXT                     -- optional higher-level grouping
#
# 2. metrics
#    id           INTEGER PRIMARY KEY AUTOINCREMENT
#    region_id    INTEGER  REFERENCES regions(id)
#    metric_name  TEXT                     -- e.g. "combined experience loss"
#    year         INTEGER                  -- fiscal year the metric applies to
#    value        REAL                     -- numeric value (can be int like 2012)
#    unit         TEXT                     -- e.g. "millions of USD", "years"
#
# The information needed to answer the target question is *only* the three rows
# where metric_name == "combined experience loss" and year == 2013 for the
# regions "u.k.", "u.s." and "other".  A wealth of additional, irrelevant
# metrics and regions are inserted to make the DB harder to navigate.
# ---------------------------------------------------------------------------

RNG = random.Random(42)  # deterministic noise for reproducibility

CORE_REGIONS = {
    "u.k.": 2012,
    "u.s.": 1219,
    "other": 402,
}

EXTRA_REGIONS = [
    "france",
    "germany",
    "italy",
    "spain",
    "netherlands",
    "canada",
    "mexico",
    "japan",
    "australia",
    "brazil",
]

# Miscellaneous metric names that are *not* required for the answer
NOISE_METRICS = [
    "restructuring cost",
    "dividend payout",
    "operating cashflow",
    "capital expenditure",
    "estimated 2014 amortization of loss",
    "amortization period (in years)",
    "goodwill impairment",
    "share-based compensation expense",
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regions (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL,
            group_name TEXT
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id   INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            year        INTEGER NOT NULL,
            value       REAL NOT NULL,
            unit        TEXT,
            FOREIGN KEY (region_id) REFERENCES regions(id)
        );
        """
    )
    conn.commit()


def insert_region(cur: sqlite3.Cursor, name: str, group: str | None = None) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO regions (name, group_name) VALUES (?, ?);", (name, group)
    )
    cur.execute("SELECT id FROM regions WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def populate_core_data(conn: sqlite3.Connection):
    """Insert the three critical rows that encode the correct answer."""
    cur = conn.cursor()
    for region, loss in CORE_REGIONS.items():
        r_id = insert_region(cur, region, group="core")
        cur.execute(
            """
            INSERT INTO metrics (region_id, metric_name, year, value, unit)
            VALUES (?, 'combined experience loss', 2013, ?, 'millions of USD');
            """,
            (r_id, loss),
        )
    conn.commit()


def populate_noise_data(conn: sqlite3.Connection):
    """Insert a bunch of irrelevant regions and metrics to distract the agent."""
    cur = conn.cursor()

    # Insert extra regions with random group assignments
    for region in EXTRA_REGIONS:
        group = RNG.choice(["europe", "americas", "apac", None])
        r_id = insert_region(cur, region, group)

        # For every extra region, create between 5 and 12 random metrics across years
        for _ in range(RNG.randint(5, 12)):
            metric = RNG.choice(NOISE_METRICS)
            year = RNG.choice([2011, 2012, 2013, 2014, 2015])
            value = round(RNG.uniform(10, 5000), 2)
            unit = RNG.choice([
                "millions of USD",
                "thousands of USD",
                "percent",
                "years",
            ])
            cur.execute(
                """
                INSERT INTO metrics (region_id, metric_name, year, value, unit)
                VALUES (?, ?, ?, ?, ?);
                """,
                (r_id, metric, year, value, unit),
            )

    # Also sprinkle noise metrics into the *core* regions (but with different years
    # or metric names) so that simple pattern matching becomes unreliable.
    for region in CORE_REGIONS.keys():
        cur.execute("SELECT id FROM regions WHERE name = ?;", (region,))
        r_id = cur.fetchone()[0]
        for metric in NOISE_METRICS:
            # purposefully choose a year other than 2013 for the core regions
            year = RNG.choice([2011, 2012, 2014, 2015])
            value = round(RNG.uniform(50, 5000), 2)
            unit = RNG.choice([
                "millions of USD",
                "thousands of USD",
                "percent",
            ])
            cur.execute(
                "INSERT INTO metrics (region_id, metric_name, year, value, unit) VALUES (?, ?, ?, ?, ?);",
                (r_id, metric, year, value, unit),
            )

    conn.commit()


def generate_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_core_data(conn)
        populate_noise_data(conn)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite DB (hard mode)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite database file.",
    )
    args = parser.parse_args()

    generate_database(Path(args.output))
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
