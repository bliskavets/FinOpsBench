import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator (minimal version)
# ---------------------------------------------------------------------------
# The purpose of this script is to create a **minimal** sqlite database that
# contains exactly the information required to compute the growth rate in net
# revenue from 2007 to 2008 for Entergy Mississippi, Inc.
# ---------------------------------------------------------------------------
# Tables created
#   1. net_revenue(year INTEGER PRIMARY KEY, amount_millions REAL)
#      • Values are stored "in millions of USD" exactly as they appear in the
#        disclosure.
# ---------------------------------------------------------------------------
# Data inserted
#   year  amount_millions
#   2007  486.9
#   2008  498.8
# ---------------------------------------------------------------------------
# The database file will (by default) be named `synthetic_finance.db`, but the
# caller can override the location with the `--output` CLI flag.
# ---------------------------------------------------------------------------


def build_database(db_path: Path):
    """Create (or recreate) the sqlite database with the required schema and rows."""

    # Make sure parent directories exist
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to keep the run idempotent
    cur.execute("DROP TABLE IF EXISTS net_revenue")

    # (Simple schema: only what is strictly required for the task)
    cur.execute(
        """
        CREATE TABLE net_revenue (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        )
        """
    )

    # Insert the two years we care about
    cur.executemany(
        "INSERT INTO net_revenue(year, amount_millions) VALUES (?, ?)",
        [
            (2007, 486.9),
            (2008, 498.8),
        ],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
