import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic database generator – STEP 2 ("minimal" version)
# -----------------------------------------------------------------------------
# The goal of this file is to create the SMALLEST database that still contains
# all information required to answer the question:
#     "What was the difference in cash payments related to exit costs at PMI
#      from 2014 to 2015 in millions?"
#
# The only numbers we really need are the cash-payment figures for 2014 and 2015
# (360 and 232, respectively).  For completeness, we also insert the 2013 value
# mentioned in the scenario (21) so that the set looks realistic.
# -----------------------------------------------------------------------------

def create_connection(path: str):
    """Create a SQLite connection, deleting the file first if it exists."""
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    cursor = conn.cursor()

    # Table holding yearly cash payments related to exit costs (in millions)
    cursor.execute(
        """
        CREATE TABLE exit_cost_cash_payments (
            year INTEGER PRIMARY KEY,
            cash_payment_millions INTEGER NOT NULL
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data extracted from the scenario description."""
    cursor = conn.cursor()
    rows = [
        (2013, 21),
        (2014, 360),
        (2015, 232),
    ]
    cursor.executemany(
        "INSERT INTO exit_cost_cash_payments (year, cash_payment_millions) VALUES (?, ?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
