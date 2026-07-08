import sqlite3
import argparse

"""
synthetic_db_generator.py

Creates a lightweight SQLite database that captures the option–pricing assumptions
shown in the scenario.  Only the columns required to ultimately answer the
question are included, but a few extra numeric columns are added to make the
schema look realistic.

Table: option_pricing_assumptions
-----------------------------------------------------------------------
| year INTEGER PRIMARY KEY                                            |
| risk_free_rate REAL  -- percent                                     |
| expected_term_years REAL                                            |
| expected_volatility REAL  -- percent                                |
| expected_dividend_yield REAL -- percent                             |
| weighted_avg_fair_value REAL -- USD                                 |
-----------------------------------------------------------------------
The script is idempotent: if the table already exists, it will be dropped and
re-created to ensure clean contents for every run.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Start fresh every time
    cur.execute("DROP TABLE IF EXISTS option_pricing_assumptions;")
    cur.execute(
        """
        CREATE TABLE option_pricing_assumptions (
            year INTEGER PRIMARY KEY,
            risk_free_rate REAL,
            expected_term_years REAL,
            expected_volatility REAL,
            expected_dividend_yield REAL,
            weighted_avg_fair_value REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data_rows = [
        # year,  risk_free_rate, expected_term, expected_volatility, dividend_yield, fair_value
        (2009, 2.5, 6.17, 41.7, 0.4, 71.03),
        (2008, 3.2, 6.25, 37.9, 0.3, 78.54),
        (2007, 4.4, 6.25, 30.9, 0.6, 41.03),
    ]
    conn.executemany(
        """INSERT INTO option_pricing_assumptions
            (year, risk_free_rate, expected_term_years, expected_volatility, expected_dividend_yield, weighted_avg_fair_value)
            VALUES (?, ?, ?, ?, ?, ?);""",
        data_rows,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for option assumptions.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create.")
    args = parser.parse_args()

    main(args.output)
