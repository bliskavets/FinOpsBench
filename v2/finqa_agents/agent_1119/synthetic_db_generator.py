import argparse
import sqlite3

"""
This script creates a minimal SQLite database that contains exactly the data
needed to answer the question:
    "what is the net change in net revenue during 2004 for entergy arkansas inc.?"

Schema
------
net_revenue
    year   INTEGER  -- fiscal year of the reported net revenue
    amount REAL     -- net revenue in millions of US dollars

Rows inserted
-------------
(2003, 998.7)
(2004, 978.4)

With these two rows, a downstream tool (added in the next step) can calculate
net_change = amount(2004) - amount(2003) = -20.3
"""

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it already exists to allow re-running the generator
    cur.execute("DROP TABLE IF EXISTS net_revenue;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE net_revenue (
            year   INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        );
        """
    )

    # Insert the required rows
    cur.executemany(
        "INSERT INTO net_revenue (year, amount) VALUES (?, ?);",
        [
            (2003, 998.7),
            (2004, 978.4),
        ],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
