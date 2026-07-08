import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Database Generator
# ---------------------------------------------------------------------------
# This script builds a tiny SQLite database that captures the information
# required to compute the percentage of fixed-income assets within total
# long-term assets under supervision for a particular year (2015 in the
# immediate question, but other years are included for completeness).
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    """Create the SQLite file and populate it with the asset data."""
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re)create database
    if db_path.exists():
        db_path.unlink()  # start from a clean slate

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a single table that stores the average monthly AUS figures
    cur.execute(
        """
        CREATE TABLE asset_supervision (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_class TEXT NOT NULL,
            year INTEGER NOT NULL,
            average_aus_billion REAL NOT NULL
        );
        """
    )

    # Data extracted from the disclosure (values are in billions)
    data_rows = [
        # year, asset_class, value
        # 2016
        (2016, "alternative investments", 149),
        (2016, "equity", 256),
        (2016, "fixed income", 578),
        (2016, "total long-term", 983),
        (2016, "liquidity products", 326),
        (2016, "total assets", 1309),
        # 2015
        (2015, "alternative investments", 145),
        (2015, "equity", 247),
        (2015, "fixed income", 530),
        (2015, "total long-term", 922),
        (2015, "liquidity products", 272),
        (2015, "total assets", 1194),
        # 2014
        (2014, "alternative investments", 145),
        (2014, "equity", 225),
        (2014, "fixed income", 499),
        (2014, "total long-term", 869),
        (2014, "liquidity products", 248),
        (2014, "total assets", 1117),
    ]

    cur.executemany(
        """INSERT INTO asset_supervision (year, asset_class, average_aus_billion)
               VALUES (?, ?, ?);""",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for AUS data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
