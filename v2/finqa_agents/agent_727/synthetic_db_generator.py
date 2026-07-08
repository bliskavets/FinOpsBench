import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic database generator (basic version)
# -----------------------------------------------------------------------------
# The goal of this script is to create the minimum set of tables and rows that
# are required to answer the question:
#   "In 2002, what was the percent of the company total future amortization and
#    maturities of indebtedness associated with leasing costs?"
#
# For the initial (non-augmented) environment we only store the capital
# expenditure data from the markdown table contained in the scenario.  The
# percentage can later be derived from the two numbers for year 2002:
#     leasing costs = 17 975
#     totals        = 59 359
# -----------------------------------------------------------------------------

CAPITAL_EXPENDITURE_ROWS = [
    # year, category, amount (integer, in thousands of USD as per scenario)
    (2002, "tenant improvements", 28011),
    (2002, "leasing costs",       17975),
    (2002, "building improvements",13373),
    (2002, "totals",              59359),

    (2001, "tenant improvements", 18416),
    (2001, "leasing costs",       13845),
    (2001, "building improvements",10873),
    (2001, "totals",              43134),

    (2000, "tenant improvements", 31955),
    (2000, "leasing costs",       17530),
    (2000, "building improvements", 6804),
    (2000, "totals",              56289),
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_expenditures (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount INTEGER NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO capital_expenditures (year, category, amount) VALUES (?, ?, ?);",
        CAPITAL_EXPENDITURE_ROWS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()