import argparse
import os
import random
import sqlite3
from typing import Dict

# ---------------------------------------------------------------------------
#  Augmented synthetic database generator for the repurchase-reserve scenario
# ---------------------------------------------------------------------------
#  Compared with the minimal DB, this version normalises the schema and adds
#  additional (distractor) metrics and years so that agents must take several
#  hops through the schema to obtain the required numbers.
# ---------------------------------------------------------------------------

# Core metrics that are ACTUALLY relevant for the question
CORE_METRIC_VALUES: Dict[str, Dict[int, float]] = {
    "balance beginning of the year": {2009: 75, 2008: 2},
    "additions for new sales": {2009: 33, 2008: 23},
    "change in estimate": {2009: 493, 2008: 59},  # <-- required metric
    "utilizations": {2009: -119, 2008: -9},
    "balance end of the year": {2009: 482, 2008: 75},
}

# Some extra, financially-sounding but IRRELEVANT metrics to increase noise
DISTRACTOR_METRICS = [
    "net income",
    "total assets",
    "tier 1 capital ratio",
    "return on equity",
    "loan loss provision",
]

# We will fill distractor metrics with random data for a range of years so that
# queries by the agent may accidently step into irrelevant territory.
RANDOM_YEARS = list(range(2006, 2011))


# ----------------------------------------------------------------------------
#                               DB CREATION
# ----------------------------------------------------------------------------

def create_db(path: str):
    """Create/overwrite the SQLite database at *path* with the augmented schema."""
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Dimension table for metrics (normalised)
    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL UNIQUE,
            category   TEXT
        )
        """
    )

    # Optional dimension table for years (not strictly needed but good normalisation)
    cur.execute(
        """
        CREATE TABLE years (
            year INTEGER PRIMARY KEY,
            description TEXT
        )
        """
    )

    # Fact table that stores values
    cur.execute(
        """
        CREATE TABLE metric_values (
            metric_id INTEGER,
            year      INTEGER,
            value     REAL,
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id),
            FOREIGN KEY(year)      REFERENCES years(year),
            PRIMARY KEY(metric_id, year)
        )
        """
    )

    # ---------------------------------------------------------------------
    # Populate the years dimension first (2006-2010 gives enough variety)
    # ---------------------------------------------------------------------
    for yr in RANDOM_YEARS:
        cur.execute(
            "INSERT INTO years(year, description) VALUES (?, ?) ON CONFLICT DO NOTHING",
            (yr, f"Fiscal year {yr}"),
        )

    # ---------------------------------------------------------------------
    # Insert the core metrics and their true values
    # ---------------------------------------------------------------------
    for metric_name, year_val_map in CORE_METRIC_VALUES.items():
        cur.execute(
            "INSERT INTO metrics(name, category) VALUES (?, ?) ON CONFLICT DO NOTHING",
            (metric_name.lower(), "repurchase reserve"),
        )
        metric_id = cur.lastrowid or cur.execute(
            "SELECT metric_id FROM metrics WHERE name = ?", (metric_name.lower(),)
        ).fetchone()[0]

        for yr, val in year_val_map.items():
            cur.execute(
                "INSERT INTO metric_values(metric_id, year, value) VALUES (?, ?, ?)",
                (metric_id, yr, val),
            )

    # ---------------------------------------------------------------------
    # Insert distractor metrics with random values to mislead naive agents
    # ---------------------------------------------------------------------
    for metric_name in DISTRACTOR_METRICS:
        cur.execute(
            "INSERT INTO metrics(name, category) VALUES (?, ?) ON CONFLICT DO NOTHING",
            (metric_name.lower(), "distractor"),
        )
        metric_id = cur.lastrowid or cur.execute(
            "SELECT metric_id FROM metrics WHERE name = ?", (metric_name.lower(),)
        ).fetchone()[0]

        for yr in RANDOM_YEARS:
            # Generate some semi-plausible random financial figures
            random_value = round(random.uniform(10, 1000), 2)
            cur.execute(
                "INSERT OR IGNORE INTO metric_values(metric_id, year, value) VALUES (?, ?, ?)",
                (metric_id, yr, random_value),
            )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
#                               CLI ENTRY POINT
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB for the scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented SQLite database successfully written to {args.output}")


if __name__ == "__main__":
    main()
