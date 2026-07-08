import argparse
import sqlite3
import os

"""
This script builds a minimal SQLite database that contains just the information
necessary to compute the percentage of the estimated fair value of the tax
benefit of net operating losses relative to the total purchase price for the
ICOS acquisition that occurred on 2007-01-29.

Database file: synthetic_finance.db (or path supplied through --output)

Schema
------
acquisitions
    id      INTEGER PRIMARY KEY
    name    TEXT            -- e.g. "ICOS acquisition"
    date    TEXT            -- ISO-8601 date string

acquisition_values
    id            INTEGER PRIMARY KEY
    acquisition_id INTEGER  -- FK → acquisitions.id
    item_name      TEXT      -- e.g. "tax benefit of net operating losses"
    fair_value     REAL      -- numeric value in millions USD

Only the rows that are strictly required for answering the question are
inserted (plus a handful of other lines for realism, but none are required by
step 2). The augmented generator (step 5) will enrich this database further.
"""

def build_database(db_path: str):
    # Remove existing DB so that reruns give a fresh database
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """CREATE TABLE acquisitions (
                id   INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                date TEXT NOT NULL
            );"""
    )

    cur.execute(
        """CREATE TABLE acquisition_values (
                id INTEGER PRIMARY KEY,
                acquisition_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                fair_value REAL NOT NULL,
                FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id)
            );"""
    )

    # Insert ICOS acquisition header row
    cur.execute(
        "INSERT INTO acquisitions (name, date) VALUES (?, ?)",
        ("ICOS acquisition", "2007-01-29")
    )
    icos_id = cur.lastrowid

    # Insert relevant valuation rows (values expressed in USD millions)
    values = [
        (icos_id, "cash and short-term investments", 197.7),
        (icos_id, "developed product technology (cialis)", 1659.9),
        (icos_id, "tax benefit of net operating losses", 404.1),
        (icos_id, "goodwill", 646.7),
        (icos_id, "total purchase price", 2320.7),
    ]

    cur.executemany(
        "INSERT INTO acquisition_values (acquisition_id, item_name, fair_value) VALUES (?, ?, ?)",
        values
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()