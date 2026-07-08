import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains exactly the
# information required to compute the answer to the question:
#   "What is the net change in net revenue during 2008?"
# -----------------------------------------------------------------------------
# Database design (initial / non-augmented version)
#   Table: net_revenue
#       year    INTEGER  PRIMARY KEY
#       amount  REAL      -- amount in millions of dollars
#
# Only two rows are required for the initial environment, one for 2007 and one
# for 2008. Additional complexity will be introduced in the augmented version.
# -----------------------------------------------------------------------------

def create_database(db_path: str) -> None:
    """Create the SQLite database and populate it with the minimal dataset."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year   INTEGER PRIMARY KEY,
            amount REAL NOT NULL -- stored in millions of USD
        );
        """
    )

    # Insert the two rows needed
    data = [
        (2007, 991.1),  # 2007 net revenue in millions
        (2008, 959.2),  # 2008 net revenue in millions
    ]
    cur.executemany("INSERT OR REPLACE INTO net_revenue (year, amount) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument("--output", required=True, help="Path where synthetic SQLite DB will be stored.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
