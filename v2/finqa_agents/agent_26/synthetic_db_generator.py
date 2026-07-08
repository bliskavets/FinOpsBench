import argparse
import sqlite3

# Data extracted from the scenario’s table (amounts are in billions of dollars)
COUNTRY_DATA = {
    2008: {
        "united states": 11.09,
        "australia": 4.30,
        "great britain": 1.97,
        "spain": 1.71,
        "italy": 1.66,
        "portugal": 0.62,
        "germany": 0.57,
        "netherlands": 0.40,
        "belgium": 0.29,
        "greece": 0.27,
        "other": 1.01,
        "total": 23.89,
    },
    2007: {
        "united states": 12.14,
        "australia": 6.10,
        "great britain": 2.93,
        "spain": 1.90,
        "italy": 1.86,
        "portugal": 0.70,
        "germany": 0.70,
        "netherlands": 0.55,
        "belgium": 0.31,
        "greece": 0.31,
        "other": 1.26,
        "total": 28.76,
    },
}


def create_db(path: str):
    """Create the SQLite database and populate it with conduit-asset data."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists (to make the generator idempotent)
    cur.execute("DROP TABLE IF EXISTS conduit_assets")

    cur.execute(
        """
        CREATE TABLE conduit_assets (
            country TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,   -- stored in billions of USD
            PRIMARY KEY (country, year)
        );
        """
    )

    records = [
        (country, year, amount)
        for year, data in COUNTRY_DATA.items()
        for country, amount in data.items()
    ]

    cur.executemany(
        "INSERT INTO conduit_assets (country, year, amount) VALUES (?, ?, ?);",
        records,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance database for conduit assets question"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
