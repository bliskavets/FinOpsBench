import argparse
import sqlite3

"""
This generator builds a minimal SQLite database that contains exactly
what is required to answer the current question:
"For 2013 and 2012, what was total non-interest income in millions?"

We create a single table, `noninterest_income`, with schema:
  year INTEGER PRIMARY KEY
  amount_millions INTEGER
and populate it with the figures extracted from the disclosure:
  • 2013  -> 286
  • 2012  -> 272
The database file is written to the location provided via --output.
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Ensure fresh start
    cur.execute("DROP TABLE IF EXISTS noninterest_income;")

    cur.execute(
        """
        CREATE TABLE noninterest_income (
            year INTEGER PRIMARY KEY,
            amount_millions INTEGER
        );
        """
    )

    # Insert the necessary rows
    income_rows = [
        (2013, 286),
        (2012, 272),
    ]
    cur.executemany("INSERT INTO noninterest_income (year, amount_millions) VALUES (?, ?);", income_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
