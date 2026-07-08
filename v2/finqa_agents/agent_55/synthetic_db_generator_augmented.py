import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py  (STEP-5)
------------------------------------------------
This script produces an *augmented* version of the synthetic SQLite database that
was created in step-2.  The goal is to complicate the underlying schema and add
irrelevant (distractor) data so that an agent must perform a longer, multi-hop
reasoning chain to reach the correct answer, yet the factual information needed
remains present.

Schema (augmented)
==================
1. entities
   - id          INTEGER PRIMARY KEY
   - name        TEXT UNIQUE NOT NULL           (e.g. "a o smith corp")
   - category    TEXT CHECK(category IN ("Company", "Index"))
   - sector      TEXT                           (extra noise)

2. cumulative_returns
   - entity_id   INTEGER NOT NULL  (FK → entities.id)
   - report_date TEXT    NOT NULL  (YYYY-MM-DD)
   - cum_return  REAL    NOT NULL
   PRIMARY KEY(entity_id, report_date)

3. sectors (purely distractive)
   - sector_code TEXT PRIMARY KEY
   - description TEXT

4. sector_membership (more noise)
   - entity_id   INTEGER NOT NULL (FK → entities.id)
   - sector_code TEXT NOT NULL    (FK → sectors.sector_code)
   PRIMARY KEY(entity_id, sector_code)

Only the first two tables are required for the answer, the remaining two are
added to increase schema size and potential distraction.
"""

# ---------------------------------------------------------------------------
# Deterministic pseudo-random filler helpers
# ---------------------------------------------------------------------------
random.seed(42)  # leave a deterministic trail so CI runs are reproducible

FAKE_COMPANIES = [
    "acme widgets inc",
    "globex corporation",
    "initech llc",
    "umbrella holdings",
    "wayne enterprises",
    "stark industries",
]

FAKE_INDICES = [
    "dow jones mini cap index",
    "nasdaq micro growth index",
]

SECTOR_CODES = {
    "IND": "Industrial",
    "TEC": "Technology",
    "HC": "Healthcare",
    "FIN": "Financials",
}

# Canonical entities required for the task
KEY_ENTITIES = {
    "a o smith corp": "Company",
    "s&p smallcap 600 index": "Index",
    "s&p 600 electrical equipment": "Index",
}

# Historical cumulative-return data for the key entities (identical to step-2)
KEY_SERIES = {
    "a o smith corp": {
        "2002-12-31": 100.00,
        "2003-12-31": 132.23,
        "2004-12-31": 115.36,
        "2005-12-31": 138.20,
        "2006-12-31": 150.26,
        "2007-12-31": 142.72,
    },
    "s&p smallcap 600 index": {
        "2002-12-31": 100.00,
        "2003-12-31": 138.79,
        "2004-12-31": 170.22,
        "2005-12-31": 183.30,
        "2006-12-31": 211.01,
        "2007-12-31": 210.39,
    },
    "s&p 600 electrical equipment": {
        "2002-12-31": 100.00,
        "2003-12-31": 126.12,
        "2004-12-31": 152.18,
        "2005-12-31": 169.07,
        "2006-12-31": 228.83,
        "2007-12-31": 253.33,
    },
}

# ---------------------------------------------------------------------------
# Database construction helpers
# ---------------------------------------------------------------------------

def make_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables for the augmented schema."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS sector_membership;
        DROP TABLE IF EXISTS sectors;
        DROP TABLE IF EXISTS cumulative_returns;
        DROP TABLE IF EXISTS entities;

        CREATE TABLE entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT CHECK(category IN ("Company", "Index")) NOT NULL,
            sector TEXT
        );

        CREATE TABLE cumulative_returns (
            entity_id INTEGER NOT NULL,
            report_date TEXT NOT NULL,
            cum_return REAL NOT NULL,
            PRIMARY KEY (entity_id, report_date),
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );

        CREATE TABLE sectors (
            sector_code TEXT PRIMARY KEY,
            description TEXT NOT NULL
        );

        CREATE TABLE sector_membership (
            entity_id INTEGER NOT NULL,
            sector_code TEXT NOT NULL,
            PRIMARY KEY (entity_id, sector_code),
            FOREIGN KEY (entity_id) REFERENCES entities(id),
            FOREIGN KEY (sector_code) REFERENCES sectors(sector_code)
        );
        """
    )


def insert_sectors(cur: sqlite3.Cursor) -> None:
    cur.executemany(
        "INSERT INTO sectors (sector_code, description) VALUES (?, ?)",
        list(SECTOR_CODES.items()),
    )


def add_entity(cur: sqlite3.Cursor, name: str, category: str) -> int:
    """Insert entity (if not exists) and return its id."""
    cur.execute(
        "INSERT OR IGNORE INTO entities (name, category, sector) VALUES (?,?,?)",
        (
            name.lower(),
            category,
            random.choice(list(SECTOR_CODES.keys())),  # random sector label
        ),
    )
    cur.execute("SELECT id FROM entities WHERE name = ?", (name.lower(),))
    return cur.fetchone()[0]


def insert_cum_returns(cur: sqlite3.Cursor, entity_id: int, series: dict) -> None:
    rows = [
        (entity_id, date, value) for date, value in series.items()
    ]
    cur.executemany(
        "INSERT INTO cumulative_returns (entity_id, report_date, cum_return) VALUES (?,?,?)",
        rows,
    )


def generate_fake_returns(base: float = 100.0) -> dict:
    """Generate a 6-year cumulative-return path to act as noise."""
    values = {}
    current = base
    for year in range(2002, 2008):
        date = f"{year}-12-31"
        if year == 2002:
            current = base
        else:
            # Random annual move ±40%
            growth_factor = random.uniform(0.6, 1.4)
            current *= growth_factor
        values[date] = round(current, 2)
    return values


# ---------------------------------------------------------------------------
# Build the entire database
# ---------------------------------------------------------------------------

def build_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    make_schema(cur)
    insert_sectors(cur)

    # 1. Insert key entities + their real series --------------------------------
    for name, category in KEY_ENTITIES.items():
        entity_id = add_entity(cur, name, category)
        insert_cum_returns(cur, entity_id, KEY_SERIES[name])

    # 2. Insert fake companies ----------------------------------------------------
    for fake in FAKE_COMPANIES:
        eid = add_entity(cur, fake, "Company")
        insert_cum_returns(cur, eid, generate_fake_returns())

    # 3. Insert fake indices ------------------------------------------------------
    for fake in FAKE_INDICES:
        eid = add_entity(cur, fake, "Index")
        insert_cum_returns(cur, eid, generate_fake_returns())

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written/overwritten",
    )
    args = parser.parse_args()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(out_path)
    build_db(conn)
    conn.close()

    print(f"Augmented synthetic database created at: {out_path}")


if __name__ == "__main__":
    main()
