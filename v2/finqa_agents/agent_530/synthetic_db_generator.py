import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic database generator (basic version)
# -----------------------------------------------------------------------------
# This script produces a minimal SQLite database that contains exactly the data
# points needed to answer the question:
#   "What was the rate of growth from 2013 to 2014 in the fair value per share?"
#
# The relevant information is stored in the "grant_fair_values" table whose
# schema is:
#     year INTEGER PRIMARY KEY,
#     fair_value REAL      -- grant-date fair value per share in USD
#
# We include three rows (2013-2015) so that an agent cannot trivially hard-code
# the two years it needs, yet the correct answer is still derivable.
# -----------------------------------------------------------------------------

def build_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS grant_fair_values (
            year INTEGER PRIMARY KEY,
            fair_value REAL
        );
        """
    )

    # Clean any existing contents in case generator is rerun
    cur.execute("DELETE FROM grant_fair_values;")

    # Insert the values taken from the scenario table
    data = [
        (2013, 40.13),
        (2014, 45.45),
        (2015, 62.10),
    ]
    cur.executemany("INSERT INTO grant_fair_values (year, fair_value) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for RSU fair values.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database to create")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
