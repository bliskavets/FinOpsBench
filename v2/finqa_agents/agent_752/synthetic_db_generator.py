import sqlite3
import argparse
from pathlib import Path

# ----------------------------------------------------------------------------
# Synthetic database generator (initial version)
# ----------------------------------------------------------------------------
# This script creates a very small SQLite database that contains exactly the
# information necessary to compute the company’s net change in cash for the
# requested years.  We purposefully model the three standard cash-flow
# components (Operating, Investing, Financing) as individual rows so that an
# agent has to aggregate them to arrive at the final answer.
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Main table holding cash-flow figures (amounts are in millions of USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flows (
            year       INTEGER NOT NULL,
            category   TEXT    NOT NULL,  -- e.g. Operating / Investing / Financing
            amount     REAL    NOT NULL,  -- signed value, in millions of USD
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    data = [
        # year,  category,     amount (in millions)
        (2016, "Operating",  1847.8),
        (2016, "Investing",  -961.2),
        (2016, "Financing",  -851.2),

        (2015, "Operating",  1679.7),
        (2015, "Investing", -1482.8),
        (2015, "Financing",  -239.7),

        (2014, "Operating",  1529.8),
        (2014, "Investing",  -959.8),
        (2014, "Financing",  -708.1),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO cash_flows (year, category, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path to the output SQLite database file.",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    args.output.parent.mkdir(parents=True, exist_ok=True)

    main(args.output)
