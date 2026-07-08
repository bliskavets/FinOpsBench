import argparse
import sqlite3
import os

# --------------------------------------------------------------------------------------
# Synthetic Database Generator for the "Ball Corporation five-year return" environment
# --------------------------------------------------------------------------------------
# The database created here contains only the information strictly required to compute
# the requested five-year percentage return for Ball Corporation.  Two tables are
# generated:
#   1. companies(id, name) – list of entities we track
#   2. returns(id, company_id, date, cumulative_return) – yearly cumulative return in
#      the standard “$100 invested on 12/31/2006” format used in shareholder return
#      comparisons.
#
# For the basic (non-augmented) environment we store data for three entities so that
# the schema already looks realistic while still being minimal:
#      • Ball Corporation
#      • DJ US Containers & Packaging Index
#      • S&P 500
# Only Ball Corporation’s figures are necessary to derive the correct answer but the
# extra rows make the database look a little less trivial even at this stage.
# --------------------------------------------------------------------------------------

def build_connection(path: str):
    """Create a SQLite connection wiping any existing file at *path*."""
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    return conn


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Enable foreign keys (good practice even in a tiny example)
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE companies (
            id     INTEGER PRIMARY KEY,
            name   TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE returns (
            id               INTEGER PRIMARY KEY,
            company_id       INTEGER NOT NULL,
            date             TEXT    NOT NULL,          -- ISO format YYYY-MM-DD
            cumulative_return REAL    NOT NULL,          -- figures like 170.70
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert minimal yet realistic data for the scenario."""
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Insert companies
    # ------------------------------------------------------------------
    companies = [
        (1, "Ball Corporation"),
        (2, "DJ US Containers & Packaging"),
        (3, "S&P 500"),
    ]
    cur.executemany("INSERT INTO companies(id, name) VALUES (?, ?);", companies)

    # ------------------------------------------------------------------
    # Insert yearly cumulative returns – only Ball Corp is strictly needed
    # ------------------------------------------------------------------
    ball_returns = [
        (1, 1, "2006-12-31", 100.00),
        (2, 1, "2007-12-31", 104.05),
        (3, 1, "2008-12-31", 97.04),
        (4, 1, "2009-12-31", 121.73),
        (5, 1, "2010-12-31", 161.39),
        (6, 1, "2011-12-31", 170.70),
    ]

    # A few distracting but plausible rows for the indices
    dj_returns = [
        (7, 2, "2006-12-31", 100.00),
        (8, 2, "2007-12-31", 106.73),
        (9, 2, "2008-12-31", 66.91),
        (10, 2, "2009-12-31", 93.98),
        (11, 2, "2010-12-31", 110.23),
        (12, 2, "2011-12-31", 110.39),
    ]

    sp_returns = [
        (13, 3, "2006-12-31", 100.00),
        (14, 3, "2007-12-31", 105.49),
        (15, 3, "2008-12-31", 66.46),
        (16, 3, "2009-12-31", 84.05),
        (17, 3, "2010-12-31", 96.71),
        (18, 3, "2011-12-31", 98.75),
    ]

    cur.executemany(
        "INSERT INTO returns(id, company_id, date, cumulative_return) VALUES (?, ?, ?, ?);",
        ball_returns + dj_returns + sp_returns,
    )

    conn.commit()


def generate_database(db_path: str):
    conn = build_connection(db_path)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB to create")
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
