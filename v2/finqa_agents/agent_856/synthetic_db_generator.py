import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator for the Entergy net-revenue scenario.

The database is intentionally minimal – it contains only the entities that are
required to answer the question "what portion of the net change in net revenue
is due to retail electric price?"  

Schema
------
1. net_revenue_year
   - year INTEGER PRIMARY KEY
   - net_revenue REAL             -- net revenue for the given year (in millions)

2. revenue_variance
   - item TEXT PRIMARY KEY        -- description of the variance item
   - amount REAL                  -- amount of the variance (in millions)

The answer can be derived as:
  ( retail electric price variance ) / ( 2016 net revenue – 2015 net revenue )

Only two rows are strictly needed, but for realism we also populate the other
variance rows that appeared in the table so that agents must pick the correct
item.
"""

NET_REVENUE_DATA = [
    (2015, 5829.0),
    (2016, 6179.0),
]

# All figures in millions, directly mirroring the scenario table
REVENUE_VARIANCE_DATA = [
    ("retail electric price", 289.0),
    ("louisiana business combination customer credits", 107.0),
    ("volume/weather", 14.0),
    ("louisiana act 55 financing savings obligation", -17.0),
    ("other", -43.0),
]


def create_database(db_path: Path):
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue_year (
            year INTEGER PRIMARY KEY,
            net_revenue REAL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_variance (
            item TEXT PRIMARY KEY,
            amount REAL
        )
        """
    )

    # Populate tables
    cur.executemany("INSERT OR REPLACE INTO net_revenue_year VALUES (?, ?)", NET_REVENUE_DATA)
    cur.executemany("INSERT OR REPLACE INTO revenue_variance VALUES (?, ?)", REVENUE_VARIANCE_DATA)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for Entergy scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(Path(args.output))
    print(f"Synthetic database created at {args.output}")