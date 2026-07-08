import argparse
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
===================================
This *augmented* version of the database generator builds on the simple schema
from the first stage but intentionally restructures the data into a small data
warehouse-like star schema.  The schema introduces indirection through dimension
and fact tables so that an agent must combine multiple hops (look-ups) to obtain
any specific metric for a given year.

Schema
------
1. dim_year
    • id   (INTEGER PRIMARY KEY)
    • year (INTEGER UNIQUE)

2. dim_metric
    • id          (INTEGER PRIMARY KEY)
    • metric_code (TEXT UNIQUE) – short code such as "NG_MKT"
    • description (TEXT)        – human-readable description
    • unit        (TEXT)        – e.g. "Bcf", "$ /Mcf"

3. fact_energy_metric
    • year_id   (INTEGER) – FK → dim_year.id
    • metric_id (INTEGER) – FK → dim_metric.id
    • value     (REAL)
    • PRIMARY KEY(year_id, metric_id)

Extra rows and metrics are inserted to create noise and make the retrieval path
less direct, while still preserving the necessary information to answer the
question about the percentage difference in *natural gas marketed* volumes
between 2010 and 2011.
"""

# ---------------------------------------------------------------------------
# Helper data definitions
# ---------------------------------------------------------------------------

YEARS: List[int] = [2008, 2009, 2010, 2011, 2012]

# (metric_code, description, unit)
METRICS: List[Tuple[str, str, str]] = [
    ("NG_MKT", "Natural gas marketed", "Bcf"),
    ("NG_GM", "Natural gas gross margin", "$ /Mcf"),
    ("PHYS_VOL", "Physically settled volumes", "Bcf"),
    # Decoy / irrelevant metrics to increase complexity
    ("NG_PROD", "Natural gas production", "Bcf"),
    ("NG_CONS", "Natural gas consumption", "Bcf"),
]

# Values for core metrics taken from the scenario table; decoy metrics are
# filled with synthetic numbers.
CORE_VALUES = {
    # metric_code : { year : value }
    "NG_MKT": {2010: 919, 2011: 845, 2012: 709, 2009: 960, 2008: 1005},
    "NG_GM":  {2010: 0.18, 2011: 0.06, 2012: -0.07, 2009: 0.12, 2008: 0.15},
    "PHYS_VOL": {2010: 1874, 2011: 1724, 2012: 1433, 2009: 1900, 2008: 1950},
}

# Generate simple synthetic numbers for production/consumption (decoys)
for metric_code in ["NG_PROD", "NG_CONS"]:
    CORE_VALUES[metric_code] = {yr: 5000 + (yr - 2008) * 50 + (0 if metric_code == "NG_PROD" else -100)
                                for yr in YEARS}


# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def generate_augmented_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing objects to keep script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS fact_energy_metric;
        DROP TABLE IF EXISTS dim_metric;
        DROP TABLE IF EXISTS dim_year;
        """
    )

    # Create dimension tables
    cur.execute(
        """
        CREATE TABLE dim_year (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE dim_metric (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_code TEXT UNIQUE NOT NULL,
            description TEXT NOT NULL,
            unit        TEXT
        )
        """
    )

    # Create fact table
    cur.execute(
        """
        CREATE TABLE fact_energy_metric (
            year_id   INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value     REAL NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES dim_year(id),
            FOREIGN KEY (metric_id) REFERENCES dim_metric(id)
        )
        """
    )

    # Populate dim_year
    cur.executemany("INSERT INTO dim_year(year) VALUES (?)", [(y,) for y in YEARS])

    # Populate dim_metric
    cur.executemany(
        "INSERT INTO dim_metric(metric_code, description, unit) VALUES (?, ?, ?)",
        METRICS,
    )

    # Build a helper map: {year: id}, {metric_code: id}
    cur.execute("SELECT id, year FROM dim_year")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, metric_code FROM dim_metric")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Populate fact_energy_metric
    fact_rows = []
    for metric_code, year_values in CORE_VALUES.items():
        metric_id = metric_id_map[metric_code]
        for year, value in year_values.items():
            year_id = year_id_map[year]
            fact_rows.append((year_id, metric_id, value))

    cur.executemany(
        "INSERT INTO fact_energy_metric(year_id, metric_id, value) VALUES (?, ?, ?)",
        fact_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database with a star schema for energy metrics.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite database file.",
    )
    args = parser.parse_args()

    generate_augmented_database(args.output)


if __name__ == "__main__":
    main()
