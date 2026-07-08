import argparse
import sqlite3
from pathlib import Path
import random

def build_schema(conn: sqlite3.Connection):
    """Create a richer schema to make the environment more challenging.

    Tables
    ------
    1. revenues
       year INTEGER PRIMARY KEY
       amount_millions REAL

    2. variance_factors
       id TEXT PRIMARY KEY
       description TEXT
       amount_millions REAL
       category TEXT  -- e.g. pricing / demand / regulatory / misc

    3. factor_meta – purely distractive, not needed for the answer but makes
       the DB noisier.
       id TEXT PRIMARY KEY
       created_ts TEXT  (ISO date-time)
       dummy_flag INTEGER
    """
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS revenues (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS variance_factors (
            id TEXT PRIMARY KEY,
            description TEXT,
            amount_millions REAL NOT NULL,
            category TEXT NOT NULL
        );
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS factor_meta (
            id TEXT PRIMARY KEY,
            created_ts TEXT,
            dummy_flag INTEGER
        );
        """
    )
    conn.commit()


def populate_revenues(conn: sqlite3.Connection):
    rows = [
        (2008, 4560.0),  # extra, distractor
        (2009, 4694.0),
        (2010, 5051.0),
        (2011, 4987.0),  # extra, distractor
    ]
    conn.executemany("INSERT OR REPLACE INTO revenues (year, amount_millions) VALUES (?, ?);", rows)


def populate_variance_factors(conn: sqlite3.Connection):
    rows = [
        (
            "retail_electric_price",
            "Change attributable to retail-electric-price actions",
            137.0,
            "pricing",
        ),
        ("fuel_recovery", "Fuel recovery rider impact", -44.0, "pricing"),
        ("volume_weather", "Demand impact due to volume / weather", 231.0, "demand"),
        (
            "provision_regulatory",
            "Provision for regulatory proceedings",
            26.0,
            "regulatory",
        ),
        (
            "rough_production_cost_equalization",
            "RPCE rider impact",
            19.0,
            "regulatory",
        ),
        (
            "ano_decommissioning_trust",
            "ANO decommissioning trust adjustment",
            -24.0,
            "special_items",
        ),
        ("other", "Miscellaneous items", 12.0, "misc"),
        # Adjacent year factors (distractors – not relevant)
        ("industrial_sales_growth", "Industrial sector 2011 growth", 180.0, "demand"),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO variance_factors (id, description, amount_millions, category)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    # Populate factor_meta with useless noisy rows
    meta_rows = [
        (rid, f"201{random.randint(0,2)}-0{random.randint(1,9)}-15T12:00:00", random.randint(0, 1))
        for rid, *_ in rows
    ]
    conn.executemany("INSERT OR REPLACE INTO factor_meta VALUES (?, ?, ?);", meta_rows)



def main(output_path: str):
    db_path = Path(output_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        build_schema(conn)
        populate_revenues(conn)
        populate_variance_factors(conn)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB for the task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
