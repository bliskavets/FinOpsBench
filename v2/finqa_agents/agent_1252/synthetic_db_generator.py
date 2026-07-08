import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator for Debt Maturity Scenario (STEP 2)
# -----------------------------------------------------------------------------
# This script creates a local SQLite database that contains only the data that
# are strictly required to answer the following question:
#   "What percentage of debt maturity was there in 2010, relative to 2006?"
# The schedule of long-term debt maturities (in thousands of US dollars) is
# stored in a single table named `debt_maturities`.  Each row represents one
# year and the corresponding amount of debt maturing in that year.
# -----------------------------------------------------------------------------

DATA = [
    (2006, 600_883),
    (2007, 329_493),
    (2008, 245_257),
    (2009, 361_449),
    (2010, 687_376),
]


def build_db(db_path: str):
    """Create the SQLite database and populate it with the synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS debt_maturities")
    cur.execute(
        """
        CREATE TABLE debt_maturities (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO debt_maturities (year, amount_thousands) VALUES (?, ?)", DATA
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
