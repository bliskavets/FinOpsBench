import argparse
import sqlite3

# ----------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# ----------------------------------------------------------------------------
# This script creates a very small SQLite database that contains only the
# information required to answer the question:
#     "During 2010, what was the return on assets?"
#
# The database contains a single table `financial_statement` with the columns
#     year           INTEGER PRIMARY KEY
#     net_earnings   REAL    -- in millions USD
#     total_assets   REAL    -- in millions USD
#
# The figures are taken from the scenario description provided in the prompt.
# ----------------------------------------------------------------------------

def build_db(db_path: str):
    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_statement (
            year INTEGER PRIMARY KEY,
            net_earnings REAL,
            total_assets REAL
        );
        """
    )

    # Data copied from the scenario (values in millions USD)
    data = [
        (2008, -2397, 4821),
        (2009,   119, 5097),
        (2010,   131, 5270),
        (2011,  -100, 6069),
        (2012,   146, 6392),
    ]

    # Insert rows (replace existing if already present)
    cur.executemany(
        """
        INSERT OR REPLACE INTO financial_statement (year, net_earnings, total_assets)
        VALUES (?, ?, ?);
        """,
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite db will be saved"
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
