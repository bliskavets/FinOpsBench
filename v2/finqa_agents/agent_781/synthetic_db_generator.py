import sqlite3
import argparse
import os

"""
This script creates a small SQLite database that models the part of the
cruise-line scenario necessary to answer the question:
"What is the average berths capacity on Mein Schiff 1 and Mein Schiff 2?"

The database has two tables:
    1. cruise_lines        – high-level information on each cruise line.
    2. ships               – one row per ship with its individual berth capacity.

Only the rows strictly required to calculate the correct answer are inserted.
(We will enrich the schema with more distractors in the augmented version.)
"""

def build_database(path: str):
    # Remove pre-existing file to guarantee idempotency when rerun
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ----------------------------------------------------------------------------------
    # Table: cruise_lines – minimal data for this step
    # ----------------------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE cruise_lines (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE,
            aggregate_capacity INTEGER,
            ship_count      INTEGER,
            notes           TEXT
        )
        """
    )

    # Insert the row for TUI Cruises referenced in the scenario
    cur.execute(
        """
        INSERT INTO cruise_lines (name, aggregate_capacity, ship_count, notes)
        VALUES
            ('TUI Cruises', 3800, 2,
             'Operates two ships, Mein Schiff 1 & 2, with an aggregate capacity of 3,800 berths')
        """
    )

    # ----------------------------------------------------------------------------------
    # Table: ships – individual ship capacities (enables averaging logic)
    # ----------------------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE ships (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE,
            cruise_line_id  INTEGER,
            capacity        INTEGER,
            FOREIGN KEY (cruise_line_id) REFERENCES cruise_lines(id)
        )
        """
    )

    # Retrieve the id of the TUI Cruises row we just inserted
    cur.execute("SELECT id FROM cruise_lines WHERE name = 'TUI Cruises'")
    tui_id = cur.fetchone()[0]

    # Insert the two ships with equal capacity so that their average is 1,900
    ships_to_insert = [
        ('Mein Schiff 1', tui_id, 1900),
        ('Mein Schiff 2', tui_id, 1900),
    ]
    cur.executemany(
        "INSERT INTO ships (name, cruise_line_id, capacity) VALUES (?, ?, ?)",
        ships_to_insert,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
