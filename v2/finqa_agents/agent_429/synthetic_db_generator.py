import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Database Generator
# ---------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains the information
# necessary to calculate the percentage change in the peer-group cumulative
# total return between 2011 and 2012.  
# ---------------------------------------------------------------------------
# Schema chosen
#   table: cumulative_returns
#       entity TEXT   – the name of the entity (peer group, jkhy, s&p 500)
#       year   INT    – the fiscal year (2010-2015 in our tiny scenario)
#       value  REAL   – the cumulative return (normalised, 2010 = 100)
# ---------------------------------------------------------------------------

DATA = {
    "jkhy": {
        2010: 100.00,
        2011: 127.44,
        2012: 148.62,
        2013: 205.60,
        2014: 263.21,
        2015: 290.88,
    },
    "peer group": {
        2010: 100.00,
        2011: 136.78,
        2012: 148.10,
        2013: 174.79,
        2014: 239.10,
        2015: 301.34,
    },
    "s&p 500": {
        2010: 100.00,
        2011: 130.69,
        2012: 137.81,
        2013: 166.20,
        2014: 207.10,
        2015: 222.47,
    },
}


def create_db(path: Path):
    """Create the SQLite database and populate it with synthetic data."""
    # Ensure parent directory exists
    if path.parent.exists() is False:
        path.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing db so that regeneration is idempotent
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            entity TEXT NOT NULL,
            year   INTEGER NOT NULL,
            value  REAL NOT NULL,
            PRIMARY KEY (entity, year)
        )
        """
    )

    # Populate
    rows = [
        (entity, yr, val)
        for entity, yearly in DATA.items()
        for yr, val in yearly.items()
    ]
    cur.executemany(
        "INSERT INTO cumulative_returns (entity, year, value) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path for the SQLite database to create",
    )
    args = parser.parse_args()

    create_db(Path(args.output))
