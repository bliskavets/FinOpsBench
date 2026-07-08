import argparse
import sqlite3
from datetime import datetime


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the scenario.

    We model a single table that stores the cumulative investment
    value (assuming an initial USD 100 invested at the first date)
    for each benchmark/index at several observation dates.
    """

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS index_returns (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name      TEXT NOT NULL,
            obs_date        TEXT NOT NULL,   -- ISO date string YYYY-MM-DD
            investment_val  REAL NOT NULL    -- cumulative value of the $100 investment
        );
        """
    )

    # For faster look-ups in the tools we are going to build later on.
    conn.execute("CREATE INDEX IF NOT EXISTS idx_idxname_date ON index_returns(index_name, obs_date);")
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data extracted from the scenario.

    The values replicate the tiny markdown table that appears in the
    scenario.  We keep only the rows & dates that are *actually*
    required to compute the requested ROI, but feel free to expand
    here if you would like to make the environment even richer.
    """

    data = {
        "q": {
            "2013-05-09": 100.0,
            "2013-12-31": 110.0,
            "2014-12-31": 140.0,
            "2015-12-31": 163.0,
            "2016-12-31": 181.0,
        },
        "peer group": {
            "2013-05-09": 100.0,
            "2013-12-31": 116.0,
            "2014-12-31": 143.0,
            "2015-12-31": 151.0,
            "2016-12-31": 143.0,
        },
        "s&p 500": {
            "2013-05-09": 100.0,
            "2013-12-31": 114.0,
            "2014-12-31": 127.0,
            "2015-12-31": 126.0,
            "2016-12-31": 138.0,
        },
    }

    rows = []
    for index_name, date_mapping in data.items():
        for iso_date, value in date_mapping.items():
            # Validate iso_date string
            datetime.strptime(iso_date, "%Y-%m-%d")  # raises if malformed
            rows.append((index_name.lower(), iso_date, value))

    conn.executemany(
        "INSERT INTO index_returns (index_name, obs_date, investment_val) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Create a synthetic finance SQLite database for the QuintilesIMS ROI scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()