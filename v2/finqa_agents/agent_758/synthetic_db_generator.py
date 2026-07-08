import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic database generator (step 2)
# -----------------------------------------------------------------------------
# This script builds an SQLite database containing exactly the information that
# is necessary to answer the question:
#   "As of December 31, 2012 what was the percent of the company’s future
#    minimum payments under its sponsorship and other marketing agreements to
#    the total?"
#
# The database consists of a single table `sponsorship_marketing_min_payments`
# holding the contractual minimum cash commitments by year as they appear in
# the scenario.  Amounts are stored as integers (thousands of USD).
# -----------------------------------------------------------------------------

def build_database(db_path: Path):
    """Creates the SQLite database and populates it with synthetic data."""

    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect (this will create the file if it does not yet exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create table from scratch for idempotency
    cur.execute("DROP TABLE IF EXISTS sponsorship_marketing_min_payments;")
    cur.execute(
        """
        CREATE TABLE sponsorship_marketing_min_payments (
            year_descriptor TEXT PRIMARY KEY,  -- e.g. '2012', '2017 and thereafter', 'total'
            amount_usd_thousands INTEGER       -- stored in thousands of USD
        );
        """
    )

    # Insert rows exactly as in the scenario (values are already in thousands)
    rows = [
        ("2012",  52855),
        ("2013",  46910),
        ("2014",  42514),
        ("2015",  22689),
        ("2016",   3580),
        ("2017 and thereafter", 966),
        ("total", 169514),  # total future minimum sponsorship and other marketing payments
    ]

    cur.executemany(
        "INSERT INTO sponsorship_marketing_min_payments (year_descriptor, amount_usd_thousands) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for sponsorship commitments question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
