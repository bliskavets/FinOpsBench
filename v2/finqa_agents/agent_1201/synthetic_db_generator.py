import argparse
import sqlite3

"""
This generator creates the minimal synthetic database required for the task.
It stores the requested retail rate increase and the net increase in revenue
for Entergy Arkansas's 2016 filing so that the correct ratio can be computed
later through high-level tools.
"""

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()
    # Drop the table if it already exists for idempotency
    cur.execute("DROP TABLE IF EXISTS rate_cases")
    # Create a very small schema sufficient for the question
    cur.execute(
        """
        CREATE TABLE rate_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            filing_year INTEGER NOT NULL,
            requested_retail_rate_increase_million REAL NOT NULL,
            net_increase_million REAL NOT NULL
        )
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()
    # Insert the single data point required for this scenario
    cur.execute(
        """
        INSERT INTO rate_cases (
            company,
            filing_year,
            requested_retail_rate_increase_million,
            net_increase_million
        ) VALUES (?, ?, ?, ?)
        """,
        (
            "Entergy Arkansas",
            2016,
            268.4,  # requested retail rate increase ($ millions)
            167.0   # net increase in revenue ($ millions)
        ),
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()