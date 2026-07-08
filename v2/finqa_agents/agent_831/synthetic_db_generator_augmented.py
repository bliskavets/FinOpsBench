import argparse
import sqlite3
import random
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------

This *augmented* generator builds on the minimal database created in step 2 but
re-structures the data and adds a considerable amount of distracting, yet
realistic looking, information.  The original question can still be answered
through the data present in the database, although it now requires the agent to
join two tables and isolate the relevant obligation type from a broader list.

Schema (high-level)
===================
1. obligation_types
   id   INTEGER PRIMARY KEY
   name TEXT UNIQUE  -- e.g. "operating leases", "purchase obligations", …

2. commitment_amounts
   id                  INTEGER PRIMARY KEY
   obligation_type_id  INTEGER NOT NULL  REFERENCES obligation_types(id)
   period              TEXT              -- one of: total, <1yr, 1-3yr, 3-5yr, >5yr
   amount_usd          INTEGER           -- stored in whole US dollars

3. company_meta        -- Completely irrelevant to the current question – noise!
   key   TEXT PRIMARY KEY
   value TEXT

Why split the data?
-------------------
Splitting the rows by period forces a 2-hop retrieval:
    obligation_type_id -> period row -> amount.  Together with the presence of
unrelated obligation types, the agent must filter and aggregate correctly.

The ground-truth numbers used to answer the question are identical to the ones
from the original table so that the expected answer ("10%") remains valid.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def insert_meta(cur: sqlite3.Cursor):
    """Insert some random company metadata that is irrelevant to the task."""
    meta_entries = {
        "company_name": "Garmin Ltd.",
        "fiscal_year_end": "2007-12-29",
        "db_generated_on": datetime.utcnow().isoformat() + "Z",
    }
    cur.executemany("INSERT OR REPLACE INTO company_meta(key, value) VALUES (?, ?)", meta_entries.items())


def insert_obligations(cur: sqlite3.Cursor):
    """Populate both obligation_types and commitment_amounts tables."""
    # Core obligations that matter for the answer
    core_data = {
        "operating leases":      [43438, 6581, 11582, 9263, 16012],
        "purchase obligations":  [ 5078,  422,  2251, 2405,     0],
        "total":                 [48516, 7003, 13833,11668, 16012],
    }

    # Additional noise obligations to increase complexity (fabricated numbers)
    noise_obligations = {
        "long-term debt":        [25000, 1000, 5000, 8000, 11000],
        "capital leases":        [ 9000, 1200, 2600, 2200, 3000],
        "other commitments":     [ 1500,  500,  600,  300,  100],
    }

    all_obligations = {**core_data, **noise_obligations}

    # Insert into obligation_types and keep a mapping id -> name
    id_map = {}
    for name in all_obligations:
        cur.execute("INSERT INTO obligation_types(name) VALUES (?)", (name,))
        id_map[name] = cur.lastrowid

    # Helper to generate period labels in same order as the list above
    periods = ["total", "<1yr", "1-3yr", "3-5yr", ">5yr"]

    rows = []
    for name, amounts in all_obligations.items():
        for period, amount in zip(periods, amounts):
            rows.append((id_map[name], period, amount))

    cur.executemany(
        """
        INSERT INTO commitment_amounts(obligation_type_id, period, amount_usd)
        VALUES (?, ?, ?)
        """,
        rows,
    )


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitment_amounts (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_type_id INTEGER NOT NULL,
            period             TEXT NOT NULL,
            amount_usd         INTEGER NOT NULL,
            FOREIGN KEY (obligation_type_id) REFERENCES obligation_types(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_meta (
            key   TEXT PRIMARY KEY,
            value TEXT
        )
        """
    )

    # Indices to speed up look-ups (and to mimic a more realistic DB)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_commitment_lookup ON commitment_amounts(obligation_type_id, period)")
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        cur = conn.cursor()
        insert_meta(cur)
        insert_obligations(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
