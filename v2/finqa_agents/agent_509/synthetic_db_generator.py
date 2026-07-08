import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a SQLite DB and populate it with the berth-supply data needed
    to answer the task. The structure purposefully mirrors the information
    found in the disclosure: each record is a (year, market, supply) triple.
    """

    # Remove pre-existing DB so that re-runs produce a clean deterministic file
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One simple table is enough for the initial version
    cur.execute(
        """
        CREATE TABLE berth_supply (
            year INTEGER NOT NULL,
            market TEXT CHECK( market IN ('global','north_america') ) NOT NULL,
            supply INTEGER NOT NULL,
            PRIMARY KEY (year, market)
        );
        """
    )

    # Insert the figures exactly as they appear in the scenario’s table
    data = {
        2004: {"global": 265_000, "north_america": 207_000},
        2005: {"global": 282_000, "north_america": 216_000},
        2006: {"global": 299_000, "north_america": 227_000},
        2007: {"global": 323_000, "north_america": 242_000},
        2008: {"global": 345_000, "north_america": 254_000},
    }

    for year, markets in data.items():
        for market, supply in markets.items():
            cur.execute(
                "INSERT INTO berth_supply (year, market, supply) VALUES (?,?,?);",
                (year, market, supply),
            )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB should be stored",
    )
    args = parser.parse_args()

    create_database(args.output)
