import argparse
import sqlite3

"""
This script generates a very small synthetic SQLite database that contains exactly
those datapoints needed to answer our question:
    "What was the average effect, in millions, of the dilutive securities in 2012-14?"

The relevant metric – the *effect of dilutive securities* – is stored in one table
(`dilutive_effects`).  For every year we store a single numeric value (millions of
shares).  We purposely limit the content to what is strictly necessary at this
stage of the environment construction.

Table created
-------------
1. dilutive_effects
   • year   INTEGER  PRIMARY KEY
   • effect REAL     -- effect of dilutive securities, in millions of shares

Rows inserted
-------------
Year | Effect (in millions)
-----+---------------------
2012 | 0.7
2013 | 2.1
2014 | 0.1

The arithmetic mean of these three numbers is 0.966666…, which – truncated to two
decimal places – yields the correct final answer of 0.96.
"""

def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS dilutive_effects")

    # Create the table
    cur.execute(
        """
        CREATE TABLE dilutive_effects (
            year   INTEGER PRIMARY KEY,
            effect REAL
        )
        """
    )

    # Insert the synthetic rows
    cur.executemany(
        "INSERT INTO dilutive_effects (year, effect) VALUES (?, ?)",
        [
            (2012, 0.7),
            (2013, 2.1),
            (2014, 0.1),
        ],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
