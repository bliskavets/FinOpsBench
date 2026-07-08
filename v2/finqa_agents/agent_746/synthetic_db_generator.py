import argparse
import sqlite3
from pathlib import Path

"""
This script creates a synthetic SQLite database that contains just the
information required to answer the question:

    "If RSUs vest, what would be the total share ownership be for all
    current executive officers and directors?"

Schema
------
1. executive_group_shares
   id              INTEGER  PRIMARY KEY
   description     TEXT     (short text description)
   current_shares  INTEGER  (shares currently counted in ownership table)

2. unvested_rsus
   id              INTEGER  PRIMARY KEY
   person_name     TEXT
   rsus_excluded   INTEGER  (number of RSUs not included in the current
                              ownership table because they are unvested)

Only those rows that are needed for the computation are inserted.  The
numbers are taken from the scenario text (foot-notes (4), (6), (8) and
(10)).  Nothing in this script reveals the final answer – it only stores
 the raw numbers the agent will later have to combine via tools.
"""

def create_db(db_path: Path):
    # (1) Connect and create tables
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS executive_group_shares (
            id INTEGER PRIMARY KEY,
            description TEXT,
            current_shares INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unvested_rsus (
            id INTEGER PRIMARY KEY,
            person_name TEXT,
            rsus_excluded INTEGER
        );
        """
    )

    # (2) Populate data that the later tools will need  ------------------

    # Base ownership for the entire group (from the table – 8,352,396)
    cur.execute(
        "INSERT INTO executive_group_shares (description, current_shares) VALUES (?, ?);",
        (
            "All current executive officers and directors as a group (14 persons)",
            8_352_396,
        ),
    )

    # Unvested RSUs that are currently excluded from the ownership table
    rsu_rows = [
        ("Timothy D. Cook", 600_000),
        ("Tony Fadell", 210_000),
        ("Tony Fadell – spouse", 40_000),
        ("Ronald B. Johnson", 450_000),
        ("Peter Oppenheimer", 450_000),
    ]
    cur.executemany(
        "INSERT INTO unvested_rsus (person_name, rsus_excluded) VALUES (?, ?);",
        rsu_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created"
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time
    create_db(db_path)


if __name__ == "__main__":
    main()
