import argparse
import sqlite3
import os
from random import randint, seed

# -----------------------------------------------------------------------------
# Synthetic data that embeds the information required to answer the question.
# We purposefully model the workforce numbers at a more granular *division* level
# to make the retrieval path longer.
# -----------------------------------------------------------------------------

seed(42)  # deterministic filler data for the "distractor" companies

# The company we ultimately care about for the question
TARGET_COMPANY_ID = 1
TARGET_COMPANY_NAME = "Goldman Sachs"

# Companies table rows: (company_id, company_name)
COMPANIES = [
    (1, "Goldman Sachs"),
    (2, "Morgan Stanley"),
    (3, "J.P. Morgan"),
]

# Divisions for each company: (division_id, company_id, division_name)
# We list Goldman divisions explicitly so that their combined staff matches the
# consolidated numbers in the original scenario.
DIVISIONS = [
    # Goldman Sachs divisions
    (1, 1, "Investment Banking"),
    (2, 1, "Market Making"),
    (3, 1, "Asset Management"),
    (4, 1, "Corporate / Other"),

    # Morgan Stanley divisions (names are irrelevant to the answer)
    (5, 2, "Institutional Securities"),
    (6, 2, "Wealth Management"),
    (7, 2, "Investment Management"),

    # J.P. Morgan divisions
    (8, 3, "Consumer & Community Banking"),
    (9, 3, "Corporate & Investment Bank"),
    (10, 3, "Commercial Banking"),
    (11, 3, "Asset & Wealth Management"),
]

# Division-level staff counts: (division_id, year, staff_count)
DIVISION_STAFF_COUNTS = [
    # ---------------- Goldman Sachs ----------------
    # 2011 totals need to sum to 33300
    (1, 2011, 8300),   # IB
    (2, 2011, 10300),  # Market Making
    (3, 2011, 7300),   # AM
    (4, 2011, 7400),   # Other

    # 2012 totals need to sum to 32400
    (1, 2012, 8100),
    (2, 2012, 10000),
    (3, 2012, 7000),
    (4, 2012, 7300),

    # 2013 totals need to sum to 32900
    (1, 2013, 8250),
    (2, 2013, 10150),
    (3, 2013, 7100),
    (4, 2013, 7400),
]

# Add distractor division staff counts for other companies (2011-2013).
for division_id in range(5, 12):  # divisions 5 to 11 inclusive
    for year in (2011, 2012, 2013):
        # Random-ish but deterministic due to the seed above
        DIVISION_STAFF_COUNTS.append((division_id, year, randint(5000, 25000)))

# Irrelevant expenses table to act as a decoy
MISC_EXPENSES = [
    # (company_id, year, category, amount_in_millions)
    (1, 2013, "Travel", 120),
    (1, 2013, "Technology", 780),
    (2, 2012, "Legal", 300),
    (3, 2011, "Marketing", 150),
]

# -----------------------------------------------------------------------------
# Helper functions to create & populate the SQLite database
# -----------------------------------------------------------------------------

def ensure_parent_dir(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables for idempotency
    cur.executescript("""
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS divisions;
        DROP TABLE IF EXISTS division_staff_counts;
        DROP TABLE IF EXISTS miscellaneous_expenses;
    """)

    cur.executescript("""
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT NOT NULL UNIQUE
        );

        CREATE TABLE divisions (
            division_id  INTEGER PRIMARY KEY,
            company_id   INTEGER NOT NULL,
            name         TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE division_staff_counts (
            division_id  INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            staff_count  INTEGER NOT NULL,
            PRIMARY KEY (division_id, year),
            FOREIGN KEY (division_id) REFERENCES divisions(division_id)
        );

        CREATE TABLE miscellaneous_expenses (
            company_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            category   TEXT NOT NULL,
            amount_mn  REAL NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
    """)
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executemany("INSERT INTO companies (company_id, name) VALUES (?, ?);", COMPANIES)
    cur.executemany(
        "INSERT INTO divisions (division_id, company_id, name) VALUES (?, ?, ?);",
        DIVISIONS,
    )
    cur.executemany(
        "INSERT INTO division_staff_counts (division_id, year, staff_count) VALUES (?, ?, ?);",
        DIVISION_STAFF_COUNTS,
    )
    cur.executemany(
        "INSERT INTO miscellaneous_expenses (company_id, year, category, amount_mn) VALUES (?, ?, ?, ?);",
        MISC_EXPENSES,
    )
    conn.commit()


# -----------------------------------------------------------------------------
# Main entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with multi-table structure.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    ensure_parent_dir(args.output)
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
