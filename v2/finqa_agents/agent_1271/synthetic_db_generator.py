import argparse
import os
import sqlite3

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains the information
required to answer the question:
    "what is the percentage change in the standby letters of credit from 2008 to 2009?"

Schema
======
1. credit_instruments
   - id            INTEGER PRIMARY KEY
   - name          TEXT UNIQUE NOT NULL

2. instrument_amounts
   - instrument_id INTEGER REFERENCES credit_instruments(id)
   - year          INTEGER
   - amount        REAL              -- value *in millions*
   PRIMARY KEY (instrument_id, year)

Only the data relevant for this scenario are inserted, but additional
rows for other instruments are included so that the database does not
reveal the answer immediately.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS credit_instruments (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS instrument_amounts (
            instrument_id INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            amount        REAL NOT NULL,
            PRIMARY KEY (instrument_id, year),
            FOREIGN KEY (instrument_id) REFERENCES credit_instruments(id)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Instrument names exactly as they appear (lower-case for consistency)
    instruments = [
        "indemnified securities financing",
        "asset purchase agreements",
        "unfunded commitments to extend credit",
        "standby letters of credit",
        # a couple of decoy instruments for extra realism
        "commercial paper conduits",
        "repurchase agreements",
    ]

    for name in instruments:
        cur.execute("INSERT OR IGNORE INTO credit_instruments(name) VALUES (?)", (name,))

    # Helper to get id
    def get_id(instr_name: str):
        cur.execute("SELECT id FROM credit_instruments WHERE name = ?", (instr_name,))
        return cur.fetchone()[0]

    data_rows = [
        # (instrument, year, amount in millions)
        ("indemnified securities financing", 2009, 365251),
        ("indemnified securities financing", 2008, 324590),
        ("asset purchase agreements", 2009, 8211),
        ("asset purchase agreements", 2008, 31780),
        ("unfunded commitments to extend credit", 2009, 18078),
        ("unfunded commitments to extend credit", 2008, 20981),
        ("standby letters of credit", 2009, 4784),
        ("standby letters of credit", 2008, 6061),
        # decoy data
        ("commercial paper conduits", 2009, 15000),
        ("commercial paper conduits", 2008, 14750),
        ("repurchase agreements", 2009, 77730),
        ("repurchase agreements", 2008, 68370),
    ]

    for instr, year, amt in data_rows:
        cur.execute(
            "INSERT OR REPLACE INTO instrument_amounts(instrument_id, year, amount) VALUES (?, ?, ?)",
            (get_id(instr), year, amt),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored",
    )
    args = parser.parse_args()

    # Remove existing DB to ensure idempotency
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
