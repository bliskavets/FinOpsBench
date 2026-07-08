import argparse
import sqlite3
from pathlib import Path

# Data taken from the scenario table (base = 100 on 2012-12-31)
DATA = {
    "DISCA": {
        "2012-12-31": 100.00,
        "2013-12-31": 139.42,
        "2014-12-31": 106.23,
        "2015-12-31": 82.27,
        "2016-12-31": 84.53,
        "2017-12-31": 69.01,
    },
    "DISCB": {
        "2012-12-31": 100.00,
        "2013-12-31": 144.61,
        "2014-12-31": 116.45,
        "2015-12-31": 85.03,
        "2016-12-31": 91.70,
        "2017-12-31": 78.01,
    },
    "DISCK": {
        "2012-12-31": 100.00,
        "2013-12-31": 143.35,
        "2014-12-31": 115.28,
        "2015-12-31": 86.22,
        "2016-12-31": 91.56,
        "2017-12-31": 72.38,
    },
    "S&P 500": {
        "2012-12-31": 100.00,
        "2013-12-31": 129.60,
        "2014-12-31": 144.36,
        "2015-12-31": 143.31,
        "2016-12-31": 156.98,
        "2017-12-31": 187.47,
    },
    "PEER GROUP": {
        "2012-12-31": 100.00,
        "2013-12-31": 163.16,
        "2014-12-31": 186.87,
        "2015-12-31": 180.10,
        "2016-12-31": 200.65,
        "2017-12-31": 208.79,
    },
}

def build_database(path: str):
    """Create the synthetic finance database at the given path."""
    # Ensure parent directory exists
    Path(path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it already exists (re-run safety)
    cur.execute("DROP TABLE IF EXISTS shareholder_returns")

    # Create table
    cur.execute(
        """
        CREATE TABLE shareholder_returns (
            symbol TEXT NOT NULL,
            date TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (symbol, date)
        )
        """
    )

    # Insert data
    for symbol, date_values in DATA.items():
        for date, value in date_values.items():
            cur.execute(
                "INSERT INTO shareholder_returns (symbol, date, value) VALUES (?, ?, ?)",
                (symbol, date, value),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for shareholder returns.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
