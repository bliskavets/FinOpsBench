import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic database generator (non-augmented version).
# -----------------------------------------------------------------------------
# The database is the only structured source the agent will be allowed to
# access through the provided tools.  For this simple, non-augmented version
# we only create the minimal table necessary to compute the growth rate of
# interest income from 2016 to 2017.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core table that stores yearly interest-income figures (amounts in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_income (
            year   INTEGER PRIMARY KEY,
            amount REAL NOT NULL  -- interest income for the given year (in millions)
        );
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    # Populate only the rows we really need for the current question.
    rows = [
        (2016, 20.1),  # interest income for 2016
        (2017, 19.4),  # interest income for 2017
    ]
    cur = conn.cursor()
    cur.executemany("INSERT OR REPLACE INTO interest_income (year, amount) VALUES (?, ?);", rows)
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)