import argparse
import sqlite3
import os

"""
This script creates a very small SQLite database that contains just enough
information to answer the question:

    "what percentage of total doors is the europe geography?"

The single table `distribution_doors` stores the number of doors (points of
sale) for each geography taken verbatim from the scenario description.  We also
explicitly store the total row so it is easily retrievable by tools that will
be built in the next steps.
"""

def create_db(path: str):
    # Remove the file if it already exists so the script is idempotent
    if os.path.exists(path):
        os.remove(path)

    con = sqlite3.connect(path)
    cur = con.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE distribution_doors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL UNIQUE,
            doors INTEGER NOT NULL
        );
        """
    )

    # Populate with the figures from the scenario
    data = [
        ("united states and canada", 5943),
        ("europe", 3919),
        ("asia", 93),
        ("total", 9955),  # we keep an explicit total for convenience
    ]

    cur.executemany(
        "INSERT INTO distribution_doors (location, doors) VALUES (?, ?);",
        data,
    )

    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
