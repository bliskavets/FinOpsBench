import argparse
import sqlite3
from pathlib import Path

"""
This script creates a minimal SQLite database that is sufficient to answer the
question: "what percentage of the purchase price was spent on acquired
technology?"

Schema
------
acquisitions
    id              INTEGER PRIMARY KEY
    name            TEXT            -- name of the company / asset acquired
    acquisition_year INTEGER        -- year of the acquisition (for realism)

acquisition_line_items
    id              INTEGER PRIMARY KEY
    acquisition_id  INTEGER         -- FK -> acquisitions.id
    line_item       TEXT            -- e.g. "acquired technology",
                                      "total consideration", etc.
    amount_millions REAL            -- dollar amount in millions

Only one acquisition (Emagic GmbH) is inserted, together with all the line
items that appear in the provided table excerpt.

The numbers come directly from the scenario description.  Storing them in the
DB in a structured way will later allow tools to query them and compute the
required percentage.
"""

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            acquisition_year INTEGER
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_line_items (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        )
        """
    )
    con.commit()


def insert_sample_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Insert the Emagic acquisition (id will be 1)
    cur.execute(
        "INSERT INTO acquisitions (name, acquisition_year) VALUES (?, ?)",
        ("Emagic GmbH", 2002),
    )
    acquisition_id = cur.lastrowid

    # Line-items derived from the scenario table (amounts in millions of $)
    line_items = [
        (acquisition_id, "net tangible assets acquired", 2.3),
        (acquisition_id, "acquired technology", 3.8),
        (acquisition_id, "tradename", 0.8),
        (acquisition_id, "in-process research and development", 0.5),
        (acquisition_id, "goodwill", 18.6),
        (acquisition_id, "total consideration", 26.0),
    ]
    cur.executemany(
        "INSERT INTO acquisition_line_items (acquisition_id, line_item, amount_millions) VALUES (?, ?, ?)",
        line_items,
    )
    con.commit()


def main(db_path: Path):
    # Ensure parent directory exists
    if db_path.exists():
        db_path.unlink()  # recreate from scratch each time
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    try:
        create_schema(con)
        insert_sample_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created",
    )
    args = parser.parse_args()

    main(Path(args.output))
