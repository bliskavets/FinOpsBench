import argparse
import random
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This is an AUGMENTED version of the initial synthetic database generator.  
# The goal is to introduce a more involved schema as well as extra — mostly
# irrelevant — data so that the correct information is still present but hidden
# behind additional hops / joins.  
#
# * The simple `risk_free_rates` table from the initial version is **not**
#   created anymore.  
# * Instead, we model the data in a small dimensional-style schema:
#     - years              (year_id PK, calendar_year)
#     - indicators         (indicator_id PK, name)
#     - indicator_values   (year_id FK, indicator_id FK, value, unit)
#
# * The risk-free rate of return is stored as an INDICATOR with the name
#   "RISK_FREE_RATE" and unit = "PERCENT".  
# * Additional noisy indicators (GDP_GROWTH, INFLATION, etc.) are generated for
#   multiple years so that an agent must pick the right rows.
# -----------------------------------------------------------------------------

YEARS = list(range(2005, 2013))  # 2005 … 2012 inclusive
PRIMARY_INDICATORS = {
    "RISK_FREE_RATE": {
        2008: 3.2,
        2009: 2.5,
        2010: 2.7,
    },
    # A couple of other indicators we will fill with synthetic numbers
    "GDP_GROWTH": {},
    "INFLATION_RATE": {},
    "EXPECTED_VOLATILITY": {},
}


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS indicators (
            indicator_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS indicator_values (
            year_id      INTEGER NOT NULL,
            indicator_id INTEGER NOT NULL,
            value        REAL    NOT NULL,
            unit         TEXT    NOT NULL,
            PRIMARY KEY (year_id, indicator_id),
            FOREIGN KEY (year_id)      REFERENCES years(year_id),
            FOREIGN KEY (indicator_id) REFERENCES indicators(indicator_id)
        );
        """
    )

    conn.commit()


def _populate_dimension_tables(conn: sqlite3.Connection):
    """Insert rows into the `years` and `indicators` dimension tables."""
    cur = conn.cursor()

    # YEARS — keep a mapping calendar_year -> year_id so we can FK later
    year_id_map = {}
    for yr in YEARS:
        cur.execute(
            "INSERT OR IGNORE INTO years (calendar_year) VALUES (?);",
            (yr,),
        )
    # Fetch IDs back
    cur.execute("SELECT year_id, calendar_year FROM years;")
    for _id, cal_yr in cur.fetchall():
        year_id_map[cal_yr] = _id

    # INDICATORS — same mapping name -> indicator_id
    indicator_id_map = {}
    for name in PRIMARY_INDICATORS.keys():
        cur.execute(
            "INSERT OR IGNORE INTO indicators (name) VALUES (?);",
            (name,),
        )
    cur.execute("SELECT indicator_id, name FROM indicators;")
    for _id, name in cur.fetchall():
        indicator_id_map[name] = _id

    conn.commit()
    return year_id_map, indicator_id_map


def _populate_fact_table(conn: sqlite3.Connection, year_id_map, indicator_id_map):
    cur = conn.cursor()

    # Helper to insert one value
    def _insert(year: int, indicator: str, value: float, unit: str = "PERCENT"):
        cur.execute(
            """
            INSERT OR REPLACE INTO indicator_values (year_id, indicator_id, value, unit)
            VALUES (?, ?, ?, ?);
            """,
            (
                year_id_map[year],
                indicator_id_map[indicator],
                value,
                unit,
            ),
        )

    # 1. Insert the TRUE values for the risk-free rate
    for year, rate in PRIMARY_INDICATORS["RISK_FREE_RATE"].items():
        _insert(year, "RISK_FREE_RATE", rate, "PERCENT")

    # 2. Insert *synthetic* data for noisy indicators for all years to distract
    #    potential agents.
    rng = random.Random(42)  # deterministic for reproducibility
    for indicator in ("GDP_GROWTH", "INFLATION_RATE", "EXPECTED_VOLATILITY"):
        for year in YEARS:
            if indicator == "GDP_GROWTH":
                val = rng.uniform(1.0, 6.0)  # percent
                unit = "PERCENT"
            elif indicator == "INFLATION_RATE":
                val = rng.uniform(0.5, 4.0)
                unit = "PERCENT"
            else:  # EXPECTED_VOLATILITY
                val = rng.uniform(20.0, 45.0)
                unit = "PERCENT"
            _insert(year, indicator, round(val, 2), unit)

    conn.commit()


def generate_database(output_path: Path):
    conn = sqlite3.connect(output_path)
    try:
        _create_schema(conn)
        year_id_map, indicator_id_map = _populate_dimension_tables(conn)
        _populate_fact_table(conn, year_id_map, indicator_id_map)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    generate_database(output_path)


if __name__ == "__main__":
    main()
