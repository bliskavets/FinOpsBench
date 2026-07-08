import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic Database Generator
# ---------------------------------------------------------------------------
# The goal of this script is to create a *minimal* SQLite database that contains
# exactly the information required to answer the question:
# "What is the tax benefit as a percentage of non-operating income (expense) on
#  a GAAP basis in 2013?"
#
# Two independent pieces of numeric data are needed:
#   1. The GAAP non-operating income (expense) for 2013.
#   2. The tax benefit (recognised in connection with the charitable
#      contribution) for 2013.
#
# To keep the schema intuitive yet sufficiently granular for later tool design
# we store each component in its dedicated table.
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table holding GAAP non-operating income / expense figures.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS gaap_nonoperating_income (
            year                INTEGER PRIMARY KEY,
            amount_millions     REAL    -- positive for income, negative for expense
        );
        """
    )

    # Table holding tax benefit values (only those stemming from charitable
    # contribution adjustments). The description column allows for easily
    # distinguishing between different types of tax items if necessary.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_benefits (
            year                INTEGER,
            description         TEXT,
            amount_millions     REAL,
            PRIMARY KEY (year, description)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert GAAP non-operating income (expense) values
    gaap_data = [
        (2011, -114.0),
        (2012, -54.0),
        (2013, 116.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO gaap_nonoperating_income (year, amount_millions) VALUES (?, ?);",
        gaap_data,
    )

    # Insert tax benefit values stemming from the charitable contribution
    tax_benefit_data = [
        (2013, "Tax benefit recognised in connection with charitable contribution", 48.0),
        # Distractor rows (not needed for the answer but realistic)
        (2012, "Deferred tax liability revaluation (UK legislation)", 30.0),
        (2011, "Deferred tax liability adjustment (state election)", 25.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO tax_benefits (year, description, amount_millions) VALUES (?, ?, ?);",
        tax_benefit_data,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the BlackRock non-operating income scenario.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic database successfully created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
