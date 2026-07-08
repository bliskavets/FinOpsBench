import argparse, sqlite3, os

"""Synthetic database generator for the PNC liquidity scenario.
Creates a minimal SQLite database that contains only the data
required to answer the question:
"2017 ending total liquid assets were what percent of total senior and subordinated debt?"

The database contains two tables:
1. liquid_assets(year INTEGER, asset_type TEXT, value_billion REAL)
2. senior_subordinated_debt(year INTEGER, report_date TEXT, value_billion REAL)

Only the data for the 2017 fiscal year that is needed to answer the
question is inserted. Additional rows may be added later in the
augmented generator to increase complexity.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table for liquidity metrics
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liquid_assets (
            year INTEGER NOT NULL,
            asset_type TEXT NOT NULL,
            value_billion REAL NOT NULL,
            PRIMARY KEY (year, asset_type)
        );
        """
    )

    # Table for senior & subordinated debt figures
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS senior_subordinated_debt (
            year INTEGER NOT NULL,
            report_date TEXT NOT NULL,  -- e.g., '2017-12-31'
            value_billion REAL NOT NULL,
            PRIMARY KEY (year, report_date)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert total liquid assets for 2017 (value taken from scenario: $90.6B)
    cur.execute(
        """
        INSERT OR REPLACE INTO liquid_assets (year, asset_type, value_billion)
        VALUES (?, ?, ?);
        """,
        (2017, "total_liquid_assets", 90.6),
    )

    # Insert senior & subordinated debt for 2017-12-31 (value taken from table: $33.3B)
    cur.execute(
        """
        INSERT OR REPLACE INTO senior_subordinated_debt (year, report_date, value_billion)
        VALUES (?, ?, ?);
        """,
        (2017, "2017-12-31", 33.3),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Remove existing DB if it exists to start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
