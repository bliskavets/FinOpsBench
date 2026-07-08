import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic DB generator for the Celanese debt-maturities scenario
# ---------------------------------------------------------------------------
# The goal of this script is to create a *minimal* SQLite database that
# contains the information required to answer the question:
#     "what is average of the debt maturities that will occur in the period
#      from 2006 to 2010 in millions"
#
# The structure is kept deliberately simple at this stage (it will be
# extended later on in the augmented version).  We only add one table that
# stores the maturity schedule the company disclosed in its financial
# statements.
# ---------------------------------------------------------------------------

def build_schema(cur: sqlite3.Cursor):
    """Create tables needed for the task."""
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities (
            year_label TEXT PRIMARY KEY,
            amount_millions INTEGER
        );
        """
    )


def populate_data(cur: sqlite3.Cursor):
    """Insert the specific debt-maturity figures appearing in the scenario."""
    rows = [
        ("2006", 155),
        ("2007", 29),
        ("2008", 22),
        ("2009", 40),
        ("2010", 28),
        ("thereafter", 3163),  # included for completeness
        ("total", 3437),       # not used for the computation but added anyway
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO debt_maturities (year_label, amount_millions) VALUES (?, ?);",
        rows,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    # Create the database file (overwriting if it exists)
    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    build_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()
    print(f"Synthetic database successfully created at: {args.output}")


if __name__ == "__main__":
    main()
