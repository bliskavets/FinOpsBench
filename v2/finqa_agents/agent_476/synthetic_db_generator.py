import argparse
import sqlite3

"""
This synthetic database models only the information required to answer the question:
"As of December 31, 2012 what was the percent of the schedule of future minimum lease
payments for non-cancelable real property operating as part of the total?"

We capture the schedule of future minimum lease payments (in thousands) in a single
SQLite table called `lease_payments`.  The table contains a textual label for each
row (e.g., "2012", "2013", "total future minimum lease payments"), the numeric amount
(in thousands), and a column `category` that allows for future extension (e.g., if we
wanted to model other lease categories besides "operating").

Only the data actually needed to compute the requested percentage are inserted.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS lease_payments;")

    # Create the table.
    cur.execute(
        """
        CREATE TABLE lease_payments (
            label TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL,
            category TEXT NOT NULL
        );
        """
    )

    # Data derived from the scenario (all figures are already "in thousands").
    payment_rows = [
        ("2012", 22926, "operating"),
        ("2013", 23470, "operating"),
        ("2014", 26041, "operating"),
        ("2015", 24963, "operating"),
        ("2016", 18734, "operating"),
        ("2017 and thereafter", 69044, "operating"),
        ("total future minimum lease payments", 185178, "operating"),
    ]

    cur.executemany(
        "INSERT INTO lease_payments (label, amount_thousands, category) VALUES (?, ?, ?);",
        payment_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db with lease payment data.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be written")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()