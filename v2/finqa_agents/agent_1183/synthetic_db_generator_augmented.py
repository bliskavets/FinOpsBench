import argparse
import sqlite3
from pathlib import Path
import random

###############################################################################
# Synthetic (augmented) finance DB generator
# -----------------------------------------
# Compared with the minimal database produced in step-2, this generator builds
# a richer schema with several extra tables and many more rows.  Only a subset
# of those tables/rows are truly needed to answer the «percent change in net
# revenue from 2013 to 2014» question; the rest are purely distractors intended
# to increase the search space for an agentic model.
###############################################################################

def create_schema(cur: sqlite3.Cursor):
    """Create all tables (whether useful or not)."""

    # Table 1 – list of financial metrics (e.g. net revenue, EBITDA, …)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL                       -- e.g.   "net revenue"
        );
        """
    )

    # Table 2 – numeric values for those metrics by year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_metrics (
            year        INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value_mn    INTEGER NOT NULL,                    -- amount in millions USD
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    # Table 3 – divisions of the company (noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS divisions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL                        -- e.g. "Utility", "Wholesale"
        );
        """
    )

    # Table 4 – a fabricated revenue breakdown per division and year (noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_components (
            year          INTEGER NOT NULL,
            division_id   INTEGER NOT NULL,
            component     TEXT    NOT NULL,                  -- e.g. "retail electric price"
            amount_mn     INTEGER NOT NULL,                  -- amount in millions
            FOREIGN KEY (division_id) REFERENCES divisions(id)
        );
        """
    )


def seed_core_data(cur: sqlite3.Cursor):
    """Insert the essential rows needed to ultimately answer the question."""

    # Ensure the metric «net revenue» exists and get its id
    cur.execute("INSERT OR IGNORE INTO metrics(name) VALUES (?)", ("net revenue",))
    cur.execute("SELECT id FROM metrics WHERE name = ?", ("net revenue",))
    (net_rev_metric_id,) = cur.fetchone()

    # Insert the two critical years – 2013 and 2014
    core_rows = [
        (2013, net_rev_metric_id, 5524),  # 2013 actual value (millions USD)
        (2014, net_rev_metric_id, 5735),  # 2014 actual value (millions USD)
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO yearly_metrics(year, metric_id, value_mn) VALUES (?, ?, ?)",
        core_rows,
    )


def seed_distractor_data(cur: sqlite3.Cursor, rng: random.Random):
    """Populate the DB with many rows that are irrelevant to the final answer."""

    # ------------- metrics -------------
    extra_metrics = [
        "operating income",
        "EBITDA",
        "gross margin",
        "cash from operations",
        "capex",
    ]
    for m in extra_metrics:
        cur.execute("INSERT OR IGNORE INTO metrics(name) VALUES (?)", (m,))

    # ------------- divisions -------------
    divisions = ["Utility", "Wholesale", "Transmission", "Renewables", "Corporate"]
    for d in divisions:
        cur.execute("INSERT OR IGNORE INTO divisions(name) VALUES (?)", (d,))

    # ------------- yearly_metrics noise -------------
    # For years 2010-2016 insert bogus values for all metrics except the two
    # essential rows already inserted.
    cur.execute("SELECT id, name FROM metrics")
    metrics_map = {name: mid for mid, name in cur.fetchall()}

    for year in range(2010, 2017):
        for metric_name, metric_id in metrics_map.items():
            if metric_name == "net revenue" and year in (2013, 2014):
                # Already inserted accurate figures – skip.
                continue
            fake_val = rng.randint(3000, 8000)  # completely arbitrary
            cur.execute(
                "INSERT OR IGNORE INTO yearly_metrics(year, metric_id, value_mn) VALUES (?, ?, ?)",
                (year, metric_id, fake_val),
            )

    # ------------- revenue_components noise -------------
    cur.execute("SELECT id, name FROM divisions")
    divisions_map = {name: did for did, name in cur.fetchall()}
    components = [
        "retail electric price",
        "asset retirement obligation",
        "volume/weather",
        "miso deferral",
        "net wholesale revenue",
        "other",
    ]

    for year in range(2012, 2015):
        for div_name, div_id in divisions_map.items():
            for component in components:
                amt = rng.randint(-50, 200)  # may be negative
                cur.execute(
                    "INSERT INTO revenue_components(year, division_id, component, amount_mn) VALUES (?, ?, ?, ?)",
                    (year, div_id, component, amt),
                )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path for the sqlite database (will be overwritten).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed to make the distractor data reproducible.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # remove old DB to start fresh

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables & populate data
    create_schema(cur)
    seed_core_data(cur)
    seed_distractor_data(cur, rng=random.Random(args.seed))

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
