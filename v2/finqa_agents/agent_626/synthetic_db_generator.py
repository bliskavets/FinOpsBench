import argparse
import sqlite3

"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains the data necessary to answer the
question: "What is the average value of operating leases during 2010–2014?"

Schema (very small on purpose):

lease_commitments
-----------------
year        TEXT   (e.g. "2010")
lease_type  TEXT   (e.g. "operating")
amount      INTEGER (amount for the given year and lease_type, in dollars)

We only populate rows that the initial / non-augmented solution really needs –
operating-lease obligations for the five individual years 2010-2014.  (The
"thereafter" bucket and other lease types will be added in the augmented
version.)
"""

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # fresh start
    cur.execute("DROP TABLE IF EXISTS lease_commitments")

    # create schema
    cur.execute(
        """
        CREATE TABLE lease_commitments (
            year TEXT NOT NULL,
            lease_type TEXT NOT NULL,
            amount INTEGER NOT NULL,
            PRIMARY KEY (year, lease_type)
        )
        """
    )

    # Insert only the rows required to compute the answer
    operating_lease_data = {
        "2010": 25978,
        "2011": 17710,
        "2012": 15358,
        "2013": 10281,
        "2014":  8371,
    }

    for yr, amt in operating_lease_data.items():
        cur.execute(
            "INSERT INTO lease_commitments (year, lease_type, amount) VALUES (?, ?, ?)",
            (yr, "operating", amt),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db with minimal data for the task")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
