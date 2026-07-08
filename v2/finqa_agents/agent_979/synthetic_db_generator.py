import argparse
import sqlite3

# Raw figures extracted from the scenario (in millions)
OPERATING_CASH_FLOW_DATA = [
    (2011, 20963),
    (2012, 18884),
    (2013, 20776),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A minimal table sufficient for the question
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow (
            year INTEGER PRIMARY KEY,
            operating_cash_million INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO cash_flow(year, operating_cash_million) VALUES (?, ?);",
        OPERATING_CASH_FLOW_DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for cash-flow question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB to create")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
