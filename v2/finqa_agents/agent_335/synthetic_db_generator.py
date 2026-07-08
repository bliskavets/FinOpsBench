import argparse
import sqlite3


# -----------------------------------------------------------------------------
# Synthetic Database Generator (Step 2)
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains exactly the
# information required to answer the target question:
# "What is the difference in millions, between additional collateral or
# termination payments for a two-notch downgrade and a one-notch downgrade at
# the end of December 2013?"
#
# The schema is intentionally simple at this stage.  Later in the augmented
# version, the schema will be expanded to increase reasoning complexity.
# -----------------------------------------------------------------------------

def build_database(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table that stores collateral/termination payment requirements under
    # different downgrade scenarios.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS collateral_payments (
            year INTEGER NOT NULL,
            notch_level TEXT NOT NULL,   -- 'one' or 'two'
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (year, notch_level)
        );
        """
    )

    # Populate the table with the values extracted from the original scenario.
    rows = [
        (2013, 'one',  911),
        (2013, 'two', 2989),
        (2012, 'one', 1534),
        (2012, 'two', 2500),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO collateral_payments (year, notch_level, amount_millions) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite database file")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
