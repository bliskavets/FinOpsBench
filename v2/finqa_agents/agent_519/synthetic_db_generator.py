import argparse
import sqlite3

"""Synthetic DB generator for the finance scenario.
Creates a minimal SQLite database that stores the amount of commercial
commitments reported net of participations, assignments and syndications
for the years 2006 and 2007.  The values are stored in billions, matching
how they are expressed in the scenario description.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # One small table is enough for the current task
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commercial_participations (
            year INTEGER PRIMARY KEY,
            amount_billion REAL NOT NULL,
            note TEXT
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert the two years that are required to answer the question
    data = [
        (2007, 8.9, "Net of participations, assignments, syndications – primarily financial services companies"),
        (2006, 8.3, "Comparable amount from previous year"),
    ]

    cur.executemany(
        """INSERT OR REPLACE INTO commercial_participations (year, amount_billion, note)
           VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
