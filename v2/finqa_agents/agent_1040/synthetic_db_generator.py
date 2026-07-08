import argparse, sqlite3, os

# -----------------------------------------------------------------------------
# Synthetic DB Generator (minimal version)
# -----------------------------------------------------------------------------
# This generator creates a very small SQLite database that is JUST sufficient to
# answer the question: "From December 2012 to December 2011, what was the change
# (in millions) in fair value of investments in private-equity funds?"
#
# Schema (single table):
#   fund_investments(
#       id                INTEGER PRIMARY KEY,
#       fund_category     TEXT,      -- e.g. "private_equity", "credit", ...
#       reporting_year    INTEGER,   -- 2012, 2011, etc.
#       fair_value_mn     REAL,      -- fair value of investments (in millions)
#       unfunded_mn       REAL       -- unfunded commitments (in millions)
#   )
#
# Only the four rows actually needed for the task are inserted, but the table is
# general enough for extension in the augmented version.
# -----------------------------------------------------------------------------

def create_connection(db_path: str):
    """Create an SQLite connection (and file) at the given path."""
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return sqlite3.connect(db_path)


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fund_investments (
            id INTEGER PRIMARY KEY,
            fund_category TEXT NOT NULL,
            reporting_year INTEGER NOT NULL,
            fair_value_mn REAL NOT NULL,
            unfunded_mn REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal dataset extracted from the scenario table."""
    data = [
        # fund_category, reporting_year, fair_value_mn, unfunded_mn
        ("private_equity", 2012, 7680, 2778),
        ("private_equity", 2011, 8074, 3514),
        ("credit",          2012, 3927, 2843),
        ("credit",          2011, 3596, 3568),
        ("hedge",           2012, 2167, 2014),
        ("hedge",           2011, 3165, 2014),
        ("real_estate",     2012, 2006,  870),
        ("real_estate",     2011, 1531, 1613)
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO fund_investments (fund_category, reporting_year, fair_value_mn, unfunded_mn)
        VALUES (?, ?, ?, ?);
        """,
        data
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    # Create database and tables
    conn = create_connection(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()