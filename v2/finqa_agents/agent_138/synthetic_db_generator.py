import argparse
import sqlite3

# Values extracted from the original scenario markdown table (in millions of dollars)
DATA = {
    2014: 9202,
    2015: 9105,
    2016: 9409,
}


def create_schema_and_load(conn: sqlite3.Connection):
    """Create the schema and load the synthetic data."""
    cur = conn.cursor()

    # Main table that stores yearly financial metrics for the Space Systems segment
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )

    # Insert net sales rows
    for year, val in DATA.items():
        cur.execute(
            "INSERT INTO financials (year, metric, value) VALUES (?, ?, ?);",
            (year, "net_sales", val),
        )

    # Add a few distracting rows (other metrics) so that the DB is not trivial
    distracting_metrics = {
        "operating_profit": {2014: 1187, 2015: 1171, 2016: 1289},
        "backlog": {2014: 20300, 2015: 17400, 2016: 18900},
    }
    for metric, yearly_dict in distracting_metrics.items():
        for yr, val in yearly_dict.items():
            cur.execute(
                "INSERT INTO financials (year, metric, value) VALUES (?, ?, ?);",
                (yr, metric, val),
            )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for Space Systems financial metrics."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved."
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema_and_load(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
