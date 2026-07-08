import argparse
import sqlite3

# --------------------------------------------------------------------------------------
# Synthetic Finance DB Generator (minimal version)
# --------------------------------------------------------------------------------------
# This script builds a very small SQLite database that contains just enough information
# to compute a single financial KPI (net margin for 2013 2nd quarter) asked in the
# scenario.  Only the sales revenue and operating income figures for each quarter of
# 2013 are inserted.  The agent will later reach the final answer via tool abstractions
# that query this database.
# --------------------------------------------------------------------------------------

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop table if it exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS quarterly_financials")

    cur.execute(
        """
        CREATE TABLE quarterly_financials (
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,           -- 1-4
            metric  TEXT    NOT NULL,           -- e.g. 'sales_revenue', 'operating_income'
            value   REAL    NOT NULL,
            PRIMARY KEY (year, quarter, metric)
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Financial data taken from the scenario table (all values are in millions USD)
    data = [
        # (year, quarter, metric, value)
        (2013, 1, "sales_revenue",     1562),
        (2013, 2, "sales_revenue",     1683),
        (2013, 3, "sales_revenue",     1637),
        (2013, 4, "sales_revenue",     1938),
        (2013, 1, "operating_income",   95),
        (2013, 2, "operating_income",   116),
        (2013, 3, "operating_income",   127),
        (2013, 4, "operating_income",   174),
    ]

    cur.executemany(
        "INSERT INTO quarterly_financials (year, quarter, metric, value) VALUES (?, ?, ?, ?)",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Filename for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
        print(f"Synthetic database successfully written to {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()