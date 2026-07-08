import argparse
import sqlite3
from pathlib import Path
import random
from datetime import datetime, timedelta

"""
Synthetic DB Generator (Augmented)
---------------------------------
This version expands the simple schema used in the earlier step into a more
normalized and noisy structure so that an agent has to reason through a
mul­ti-table set-up and ignore a significant amount of irrelevant data.  

Schema overview
===============
1. entities
   - id INTEGER PRIMARY KEY
   - name TEXT UNIQUE NOT NULL
   - category TEXT  -- e.g. "company", "index", "commodity", etc.

2. calendar
   - id INTEGER PRIMARY KEY
   - cal_date TEXT UNIQUE NOT NULL  (stored as ISO date string, but we keep the
     original filing format alongside in display columns inside other tables
     to create additional complexity.)

3. filings  (one filing per entity per date; holds the source document meta)
   - id INTEGER PRIMARY KEY
   - entity_id  REFERENCES entities(id)
   - calendar_id REFERENCES calendar(id)
   - filing_type TEXT      -- e.g. "10-K", "10-Q", "8-K"
   - doc_url TEXT          -- fake URL
   - UNIQUE(entity_id, calendar_id, filing_type)

4. returns  (actual cumulative return numbers used in this question)
   - filing_id REFERENCES filings(id)
   - cumulative_return REAL NOT NULL
   - display_date TEXT     -- keeps the original "12/31/2014" form to make it
     possible to write tools that accept that literal string while internally
     resolving through joins.
   - PRIMARY KEY (filing_id)

5. dividends  (noise table ‑ not required for the answer)
   - id INTEGER PRIMARY KEY
   - entity_id  REFERENCES entities(id)
   - calendar_id REFERENCES calendar(id)
   - dividend REAL

The goal is to keep the answer reachable (a few joins) yet hide it among other
irrelevant rows, dates and entities.
"""

UPS_NAME = "united parcel service inc ."
SP500_NAME = "standard & poor 2019s 500 index"

# All dates we want to cover (including extra noise years)
DATE_STRINGS = [
    "12/31/2008",  # noise (year before the baseline)
    "12/31/2009",
    "12/31/2010",
    "12/31/2011",
    "12/31/2012",
    "12/31/2013",
    "12/31/2014",
    "12/31/2015",  # noise (year after target date)
]

# Returns for the two key entities (taken from the original table)
UPS_RETURNS = {
    "12/31/2009": 100.00,
    "12/31/2010": 130.29,
    "12/31/2011": 135.35,
    "12/31/2012": 140.54,
    "12/31/2013": 205.95,
    "12/31/2014": 223.79,
}

SP500_RETURNS = {
    "12/31/2009": 100.00,
    "12/31/2010": 115.06,
    "12/31/2011": 117.48,
    "12/31/2012": 136.26,
    "12/31/2013": 180.38,
    "12/31/2014": 205.05,
}

# Additional noise entities we seed with random-ish data
NOISE_ENTITIES = [
    ("acme logistics corp.", "company"),
    ("global shipping co.", "company"),
    ("north-atlantic freight index", "index"),
    ("nasdaq composite index", "index"),
]

random.seed(42)  # deterministic fake numbers


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS entities (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS calendar (
            id INTEGER PRIMARY KEY,
            cal_date TEXT UNIQUE NOT NULL  -- ISO date string yyyy-mm-dd
        );

        CREATE TABLE IF NOT EXISTS filings (
            id INTEGER PRIMARY KEY,
            entity_id INTEGER NOT NULL REFERENCES entities(id),
            calendar_id INTEGER NOT NULL REFERENCES calendar(id),
            filing_type TEXT NOT NULL,
            doc_url TEXT NOT NULL,
            UNIQUE(entity_id, calendar_id, filing_type)
        );

        CREATE TABLE IF NOT EXISTS returns (
            filing_id INTEGER PRIMARY KEY REFERENCES filings(id) ON DELETE CASCADE,
            cumulative_return REAL NOT NULL,
            display_date TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS dividends (
            id INTEGER PRIMARY KEY,
            entity_id INTEGER NOT NULL REFERENCES entities(id),
            calendar_id INTEGER NOT NULL REFERENCES calendar(id),
            dividend REAL NOT NULL
        );
        """
    )
    conn.commit()


def iso_from_mmddyyyy(date_str: str) -> str:
    # input "12/31/2014" -> "2014-12-31"
    dt = datetime.strptime(date_str, "%m/%d/%Y")
    return dt.strftime("%Y-%m-%d")


def seed_entities(conn: sqlite3.Connection):
    cur = conn.cursor()
    all_entities = [(UPS_NAME, "company"), (SP500_NAME, "index")] + NOISE_ENTITIES
    cur.executemany("INSERT OR IGNORE INTO entities (name, category) VALUES (?, ?);", all_entities)
    conn.commit()


def seed_calendar(conn: sqlite3.Connection):
    cur = conn.cursor()
    iso_dates = [(iso_from_mmddyyyy(ds),) for ds in DATE_STRINGS]
    cur.executemany("INSERT OR IGNORE INTO calendar (cal_date) VALUES (?);", iso_dates)
    conn.commit()


def _get_id(cur, table: str, where_field: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {where_field} = ?", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{table}.{where_field}={value!r} not found")
    return row[0]


def seed_filings_and_returns(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper to insert one filing and linked return
    def insert_filing(entity_name: str, date_str: str, return_val: float | None):
        entity_id = _get_id(cur, "entities", "name", entity_name)
        cal_id = _get_id(cur, "calendar", "cal_date", iso_from_mmddyyyy(date_str))
        filing_type = random.choice(["10-K", "10-Q", "8-K"])
        doc_url = f"https://sec.gov/{entity_id}/{date_str.replace('/', '')}/{filing_type.lower()}"

        cur.execute(
            "INSERT OR IGNORE INTO filings (entity_id, calendar_id, filing_type, doc_url) VALUES (?, ?, ?, ?);",
            (entity_id, cal_id, filing_type, doc_url),
        )
        filing_id = cur.lastrowid or _get_id(
            cur,
            "filings",
            "rowid",  # rowid is same as id for PRIMARY KEY
            cur.lastrowid,
        )

        if return_val is not None:
            cur.execute(
                "INSERT OR REPLACE INTO returns (filing_id, cumulative_return, display_date) VALUES (?, ?, ?);",
                (filing_id, return_val, date_str),
            )

    # Seed UPS and S&P500 with real returns for each required date
    for d, val in UPS_RETURNS.items():
        insert_filing(UPS_NAME, d, val)
    for d, val in SP500_RETURNS.items():
        insert_filing(SP500_NAME, d, val)

    # Add additional dates with NULL returns (simulate filings without that metric)
    no_return_dates = set(DATE_STRINGS) - set(UPS_RETURNS.keys())
    for entity in (UPS_NAME, SP500_NAME):
        for d in no_return_dates:
            insert_filing(entity, d, None)

    # Seed noise entities with random cumulative returns including for the target date
    for noise_name, _cat in NOISE_ENTITIES:
        for d in DATE_STRINGS:
            rand_val = round(random.uniform(80, 260), 2)
            # Roughly half the filings miss the cumulative_return column
            return_val = rand_val if random.random() < 0.5 else None
            insert_filing(noise_name, d, return_val)

    conn.commit()


def seed_dividends(conn: sqlite3.Connection):
    """Pure noise: random quarterly dividends."""
    cur = conn.cursor()
    entity_ids = [row[0] for row in cur.execute("SELECT id FROM entities")]  # list of ids
    cal_ids = [row[0] for row in cur.execute("SELECT id FROM calendar")]

    for eid in entity_ids:
        for cid in cal_ids:
            if random.random() < 0.3:  # only some dates have dividends
                dividend = round(random.uniform(0.1, 2.0), 2)
                cur.execute(
                    "INSERT INTO dividends (entity_id, calendar_id, dividend) VALUES (?, ?, ?);",
                    (eid, cid, dividend),
                )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    if output_path.exists():
        output_path.unlink()  # always start fresh

    conn = sqlite3.connect(str(output_path))

    try:
        create_schema(conn)
        seed_entities(conn)
        seed_calendar(conn)
        seed_filings_and_returns(conn)
        seed_dividends(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database created at {output_path.resolve()}")


if __name__ == "__main__":
    main()
