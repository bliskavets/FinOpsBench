import argparse
import sqlite3

# -------------------------------------------------------------
# Synthetic Database Generator (Step 2: minimal version)
# -------------------------------------------------------------
# This script builds a tiny SQLite database that includes just
# enough data to answer the question:
#   "The 3.95% notional swap was how much of the total notional
#    swap principle?"
#
# We model the two swap agreements that are listed in the source
# scenario.  One has a 3.95% rate and a notional of 150,000; the
# other has a 4.08% rate and a notional of 100,000.  Storing both
# rows allows downstream tooling to (1) retrieve the notional for
# the 3.95% swap and (2) compute the total notional outstanding by
# summing all rows.
#
# The database contains exactly one table:
#   swap_agreements(id INTEGER PRIMARY KEY,
#                   description TEXT,
#                   notional_amount INTEGER,   -- stored in dollars
#                   interest_rate TEXT,        -- e.g. "3.95%"
#                   term TEXT,
#                   carrying_fair TEXT)
# -------------------------------------------------------------

def create_connection(db_path: str):
    """Create a database connection to the SQLite database."""
    conn = sqlite3.connect(db_path)
    return conn


def init_db(conn: sqlite3.Connection):
    """Create tables required for the scenario."""
    cur = conn.cursor()

    # Drop table if it exists to allow re-generation
    cur.execute("DROP TABLE IF EXISTS swap_agreements")

    cur.execute(
        """
        CREATE TABLE swap_agreements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            notional_amount INTEGER NOT NULL,
            interest_rate TEXT NOT NULL,
            term TEXT,
            carrying_fair TEXT
        )
        """
    )
    conn.commit()


def populate_db(conn: sqlite3.Connection):
    """Insert synthetic data needed to answer the task."""
    rows = [
        {
            "description": "interest rate swap agreement",
            "notional_amount": 150000,  # $150,000
            "interest_rate": "3.95%",
            "term": "expiring in 2009",
            "carrying_fair": "-369 (369)"
        },
        {
            "description": "interest rate swap agreement",
            "notional_amount": 100000,  # $100,000
            "interest_rate": "4.08%",
            "term": "expiring in 2010",
            "carrying_fair": "-571 (571)"
        }
    ]

    cur = conn.cursor()
    for row in rows:
        cur.execute(
            """
            INSERT INTO swap_agreements (description, notional_amount, interest_rate, term, carrying_fair)
            VALUES (:description, :notional_amount, :interest_rate, :term, :carrying_fair)
            """,
            row,
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for swap agreements question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite file to create")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        init_db(conn)
        populate_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
