import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Create a synthetic finance database containing cumulative total return data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clean-up in case this script is re-run
    cur.execute("DROP TABLE IF EXISTS cumulative_returns")

    # Simple schema for this initial environment
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            year INTEGER NOT NULL,
            cumulative_value REAL NOT NULL
        )
        """
    )

    # Populate the table with values taken from the scenario
    data = [
        ("Edwards Lifesciences", 2012, 127.54),
        ("Edwards Lifesciences", 2013, 93.01),
        ("Edwards Lifesciences", 2014, 180.17),
        ("Edwards Lifesciences", 2015, 223.42),
        ("Edwards Lifesciences", 2016, 265.06),
        ("S&P 500", 2012, 116.00),
        ("S&P 500", 2013, 153.58),
        ("S&P 500", 2014, 174.60),
        ("S&P 500", 2015, 177.01),
        ("S&P 500", 2016, 198.18),
        ("S&P 500 Healthcare Equipment Index", 2012, 117.42),
        ("S&P 500 Healthcare Equipment Index", 2013, 150.28),
        ("S&P 500 Healthcare Equipment Index", 2014, 181.96),
        ("S&P 500 Healthcare Equipment Index", 2015, 194.37),
        ("S&P 500 Healthcare Equipment Index", 2016, 207.46),
    ]

    cur.executemany(
        "INSERT INTO cumulative_returns (company, year, cumulative_value) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    # Ensure the parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    create_db(args.output)


if __name__ == "__main__":
    main()
