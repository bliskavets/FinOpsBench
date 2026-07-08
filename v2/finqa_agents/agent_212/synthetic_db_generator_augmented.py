import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
An augmented version of the synthetic‐database generator.  Compared to the
original, the schema is split across multiple related tables so that an agent
has to perform joins / aggregations to reach the final answer.

Schema overview
---------------
1. countries
   - country_code TEXT  PRIMARY KEY  (e.g. "US", "IN")
   - country_name TEXT
   - region       TEXT  -- "domestic" / "international"

2. site_stats (aggregated, one row per country & year)
   - id            INTEGER  PRIMARY KEY AUTOINCREMENT
   - year          INTEGER  NOT NULL
   - country_code  TEXT     NOT NULL  REFERENCES countries(country_code)
   - acquired      INTEGER  NOT NULL  -- sites acquired during the year
   - constructed   INTEGER  NOT NULL  -- sites constructed during the year

To compute the number of *new* sites for any (region, year) pair an agent must:
   * join site_stats with countries on country_code
   * filter by the desired region
   * sum(acquired + constructed)
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (or replace) the SQLite database at *db_path*."""
    # Ensure parent directory exists.
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    # Overwrite if an old DB exists – keeps regeneration idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE countries (
            country_code TEXT PRIMARY KEY,
            country_name TEXT NOT NULL,
            region       TEXT NOT NULL CHECK (region IN ('domestic', 'international'))
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE site_stats (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            country_code TEXT    NOT NULL,
            acquired     INTEGER NOT NULL,
            constructed  INTEGER NOT NULL,
            FOREIGN KEY(country_code) REFERENCES countries(country_code)
        );
        """
    )

    conn.commit()


def populate_countries(conn: sqlite3.Connection):
    countries: List[Tuple[str, str, str]] = [
        ("US", "United States", "domestic"),
        # International sample countries
        ("IN", "India", "international"),
        ("MX", "Mexico", "international"),
        ("BR", "Brazil", "international"),
        ("CL", "Chile", "international"),
        ("CO", "Colombia", "international"),
        ("PE", "Peru", "international"),
        # A distractor country that does not affect the 2010 answer
        ("CA", "Canada", "international"),
    ]
    conn.executemany(
        "INSERT INTO countries(country_code, country_name, region) VALUES(?,?,?);",
        countries,
    )
    conn.commit()


def _split_acquired_constructed(total: int) -> Tuple[int, int]:
    """Deterministically split *total* into (acquired, constructed)."""
    acquired = total // 2
    constructed = total - acquired
    return acquired, constructed


def populate_site_stats(conn: sqlite3.Connection):
    """Insert synthetic yearly statistics for each country."""
    # Hard-coded distribution that sums up to the figures from the original task.
    data: Dict[int, Dict[str, int]] = {
        2010: {
            "US": 947,
            "IN": 4000,
            "MX": 1000,
            "BR": 800,
            "CL": 400,
            "CO": 300,
            "PE": 365,
        },
        2009: {
            "US": 528,
            "IN": 1500,
            "MX": 500,
            "BR": 400,
            "CL": 300,
            "CO": 150,
            "PE": 172,
        },
        2008: {
            "US": 160,
            "IN": 400,
            "MX": 150,
            "BR": 90,
            "CL": 60,
            "CO": 40,
            "PE": 61,
        },
        # Additional year to add noise / complexity.
        2011: {
            "US": 1100,
            "IN": 4200,
            "MX": 1100,
            "BR": 900,
            "CL": 450,
            "CO": 350,
            "PE": 400,
            "CA": 500,
        },
    }

    rows: List[Tuple[int, str, int, int]] = []
    for year, country_map in data.items():
        for country_code, total in country_map.items():
            acquired, constructed = _split_acquired_constructed(total)
            rows.append((year, country_code, acquired, constructed))

    conn.executemany(
        """
        INSERT INTO site_stats(year, country_code, acquired, constructed)
        VALUES(?,?,?,?);
        """,
        rows,
    )
    conn.commit()


def main(output_path: str):
    conn = create_connection(output_path)
    create_tables(conn)
    populate_countries(conn)
    populate_site_stats(conn)
    conn.close()
    print(f"Augmented synthetic finance DB created at: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created.",
    )
    args = parser.parse_args()

    main(args.output)
