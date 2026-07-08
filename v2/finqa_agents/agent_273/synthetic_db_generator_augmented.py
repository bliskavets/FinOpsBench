import argparse
import sqlite3
from pathlib import Path
from typing import Dict

# ---------------------------------------------------------------------------
#  AUGMENTED SYNTHETIC DB GENERATOR  
# ---------------------------------------------------------------------------
#  The objective of the database is still to allow answering the question      
#  “Did Apple outperform the S&P Information Technology Index in September     
#  2018?”.  However, compared with the initial version, the schema is split    
#  across multiple tables and additional noise entities / years are added to   
#  raise the reasoning complexity.                                             
# ---------------------------------------------------------------------------

# Core data that is *relevant* to the final answer
CORE_RETURN_DATA: Dict[str, Dict[str, float]] = {
    "apple inc .": {
        "september2013": 100.0,
        "september2014": 149.0,
        "september2015": 173.0,
        "september2016": 174.0,
        "september2017": 242.0,
        "september2018": 359.0,
    },
    "s&p information technology index": {
        "september2013": 100.0,
        "september2014": 129.0,
        "september2015": 132.0,
        "september2016": 162.0,
        "september2017": 209.0,
        "september2018": 275.0,
    },
}

# Additional *distractor* indices / companies. These will be inserted into the
# same tables so that a naïve agent might have to sift through more rows.
DISTRACTOR_DATA: Dict[str, Dict[str, float]] = {
    "microsoft corp.": {
        "september2013": 100.0,
        "september2014": 125.0,
        "september2015": 145.0,
        "september2016": 180.0,
        "september2017": 230.0,
        "september2018": 320.0,
    },
    "alphabet inc.": {
        "september2013": 100.0,
        "september2014": 128.0,
        "september2015": 150.0,
        "september2016": 170.0,
        "september2017": 215.0,
        "september2018": 290.0,
    },
    "nasdaq composite index": {
        "september2013": 100.0,
        "september2014": 120.0,
        "september2015": 125.0,
        "september2016": 140.0,
        "september2017": 170.0,
        "september2018": 210.0,
    },
}

# Helper ---------------------------------------------------------------------

def ensure_parent(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)

# Schema ---------------------------------------------------------------------

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # Table 1: entities (companies / indices)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS entities (
            entity_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            ticker      TEXT,
            entity_type TEXT NOT NULL -- e.g. 'company', 'index'
        );
        """
    )

    # Table 2: date dimension – one row per fiscal year "SeptemberYYYY"
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS date_dimension (
            date_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            label    TEXT NOT NULL UNIQUE,  -- e.g. 'september2018'
            year     INTEGER NOT NULL,
            month    INTEGER NOT NULL
        );
        """
    )

    # Table 3: cumulative returns – fact table linking entities and dates
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            entity_id INTEGER NOT NULL,
            date_id   INTEGER NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (entity_id, date_id),
            FOREIGN KEY (entity_id) REFERENCES entities(entity_id),
            FOREIGN KEY (date_id)   REFERENCES date_dimension(date_id)
        );
        """
    )

    # A completely irrelevant noise table – never used in correct plan
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_transactions (
            tx_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id   INTEGER NOT NULL,
            tx_date     TEXT NOT NULL,
            volume      INTEGER NOT NULL,
            price       REAL    NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(entity_id)
        );
        """
    )
    con.commit()

# Data insertion -------------------------------------------------------------

def _insert_entity(cur: sqlite3.Cursor, name: str):
    entity_type = "company" if "index" not in name else "index"
    ticker = None  # Not essential for this scenario
    cur.execute(
        "INSERT OR IGNORE INTO entities (name, ticker, entity_type) VALUES (?,?,?)",
        (name.lower(), ticker, entity_type),
    )


def _insert_date(cur: sqlite3.Cursor, label: str):
    # Extract year (4 trailing digits) and static month 9 (September)
    year = int(label[-4:])
    month = 9
    cur.execute(
        "INSERT OR IGNORE INTO date_dimension (label, year, month) VALUES (?,?,?)",
        (label, year, month),
    )


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Combine core and distractor data
    combined = {**CORE_RETURN_DATA, **DISTRACTOR_DATA}

    # First pass: insert all unique entities & dates
    for entity, yearly in combined.items():
        _insert_entity(cur, entity)
        for label in yearly.keys():
            _insert_date(cur, label)
    con.commit()

    # Build helper dicts to resolve ids
    cur.execute("SELECT entity_id, name FROM entities")
    entity_map = {name: eid for eid, name in cur.fetchall()}
    cur.execute("SELECT date_id, label FROM date_dimension")
    date_map = {label: did for did, label in cur.fetchall()}

    # Second pass: insert fact rows
    rows = []
    for entity, yearly in combined.items():
        for label, value in yearly.items():
            rows.append((entity_map[entity.lower()], date_map[label], value))

    cur.executemany(
        "INSERT OR IGNORE INTO cumulative_returns (entity_id, date_id, value) VALUES (?,?,?)",
        rows,
    )

    # Populate noise table with fake transactions (not used in reasoning)
    noise_rows = []
    for eid in entity_map.values():
        for yr in range(2013, 2019):
            noise_rows.append((eid, f"{yr}-09-30", 1000 + eid, 10.0 + eid * 0.1))
    cur.executemany(
        "INSERT INTO equity_transactions (entity_id, tx_date, volume, price) VALUES (?,?,?,?)",
        noise_rows,
    )

    con.commit()

# Main entry -----------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance database for the Apple vs. S&P IT Index scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the output SQLite database file (will be overwritten if exists)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh
    ensure_parent(db_path)

    con = sqlite3.connect(str(db_path))
    try:
        create_schema(con)
        populate_data(con)
        print(f"[augmented generator] Synthetic DB created at {db_path.resolve()}")
    finally:
        con.close()


if __name__ == "__main__":
    main()