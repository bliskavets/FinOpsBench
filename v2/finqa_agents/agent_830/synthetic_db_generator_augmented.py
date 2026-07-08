import argparse
import sqlite3
import datetime
import random
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Augmented Synthetic Database Generator for the PMI vs. S&P 500 Scenario
# ---------------------------------------------------------------------------
# Compared with the minimal database (single-table) created in step 2, the
# augmented version deliberately introduces a richer, multi-table schema that
# more closely resembles a real-world financial data warehouse.  The extra
# tables and (irrelevant) rows are meant to increase the search space that an
# agent must navigate.
#
# Schema Overview
# ---------------
# 1. entities
#       id           INTEGER  PRIMARY KEY
#       name         TEXT     UNIQUE NOT NULL  (e.g. "PMI", "S&P 500")
#       category     TEXT                 (e.g. "equity", "broad_index")
#
# 2. dates
#       id           INTEGER  PRIMARY KEY
#       date_text    TEXT     UNIQUE NOT NULL (e.g. "december 31 2015")
#       year         INTEGER  NOT NULL
#       month        INTEGER  NOT NULL
#       day          INTEGER  NOT NULL
#
# 3. cumulative_returns
#       id           INTEGER  PRIMARY KEY
#       entity_id    INTEGER  NOT NULL  REFERENCES entities(id)
#       date_id      INTEGER  NOT NULL  REFERENCES dates(id)
#       cumulative_value REAL NOT NULL   -- value given $100 invested on 12-31-2010
#       UNIQUE(entity_id, date_id)
#
# 4. misc_market_data  (pure distraction, never queried by the reference plan)
#       id           INTEGER  PRIMARY KEY
#       date_id      INTEGER  NOT NULL  REFERENCES dates(id)
#       index_name   TEXT     NOT NULL
#       value        REAL     NOT NULL
#
# Only tables (1)-(3) are *needed* to answer the question, but table (4) and
# additional rows / entities are inserted to obscure the shortest path.
# ---------------------------------------------------------------------------

ENTITY_DEFS: List[Tuple[str, str]] = [
    ("PMI", "equity"),
    ("S&P 500", "broad_index"),
    ("Compensation Survey Group", "peer_group"),  # still present but not used
    ("MSCI World", "broad_index"),                # noise
    ("Dow Jones Industrial Average", "broad_index")  # noise
]

# Original factual cumulative values needed for the task
FACTUAL_DATA: Dict[str, List[Tuple[str, float]]] = {
    "PMI": [
        ("december 31 2010", 100.00),
        ("december 31 2011", 139.80),
        ("december 31 2012", 154.60),
        ("december 31 2013", 167.70),
        ("december 31 2014", 164.20),
        ("december 31 2015", 186.20),
    ],
    "S&P 500": [
        ("december 31 2010", 100.00),
        ("december 31 2011", 102.10),
        ("december 31 2012", 118.50),
        ("december 31 2013", 156.80),
        ("december 31 2014", 178.30),
        ("december 31 2015", 180.80),
    ],
    "Compensation Survey Group": [
        ("december 31 2010", 100.00),
        ("december 31 2011", 114.10),
        ("december 31 2012", 128.00),
        ("december 31 2013", 163.60),
        ("december 31 2014", 170.10),
        ("december 31 2015", 179.20),
    ],
}

# Generate synthetic noise for the two extra indices
NOISE_DATES = [
    "december 31 2008",
    "december 31 2009",
    "december 31 2010",
    "december 31 2011",
    "december 31 2012",
    "december 31 2013",
    "december 31 2014",
    "december 31 2015",
    "december 31 2016",
    "december 31 2017",
]

random.seed(42)  # deterministic noise

NOISE_DATA: Dict[str, List[Tuple[str, float]]] = {}
for idx_name in ["MSCI World", "Dow Jones Industrial Average"]:
    values: List[Tuple[str, float]] = []
    base = random.uniform(85, 115)
    for date_str in NOISE_DATES:
        # Random walk but always positive
        base *= random.uniform(0.95, 1.15)
        values.append((date_str, round(base, 2)))
    NOISE_DATA[idx_name] = values

# Helper -------------------------------------------------------------------

def parse_date_components(date_str: str) -> Tuple[int, int, int]:
    """Convert textual date (e.g. 'december 31 2015') to (year, month, day)."""
    dt = datetime.datetime.strptime(date_str.title(), "%B %d %Y")
    return dt.year, dt.month, dt.day


# SQL statements ------------------------------------------------------------

CREATE_ENTITIES = """
CREATE TABLE IF NOT EXISTS entities (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    category TEXT
);
"""

CREATE_DATES = """
CREATE TABLE IF NOT EXISTS dates (
    id INTEGER PRIMARY KEY,
    date_text TEXT UNIQUE NOT NULL,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day INTEGER NOT NULL
);
"""

CREATE_CUM_RETURNS = """
CREATE TABLE IF NOT EXISTS cumulative_returns (
    id INTEGER PRIMARY KEY,
    entity_id INTEGER NOT NULL,
    date_id INTEGER NOT NULL,
    cumulative_value REAL NOT NULL,
    UNIQUE(entity_id, date_id),
    FOREIGN KEY(entity_id) REFERENCES entities(id),
    FOREIGN KEY(date_id)   REFERENCES dates(id)
);
"""

CREATE_MISC_MARKET = """
CREATE TABLE IF NOT EXISTS misc_market_data (
    id INTEGER PRIMARY KEY,
    date_id INTEGER NOT NULL,
    index_name TEXT NOT NULL,
    value REAL NOT NULL,
    FOREIGN KEY(date_id) REFERENCES dates(id)
);
"""


def create_schema(cur: sqlite3.Cursor):
    cur.execute(CREATE_ENTITIES)
    cur.execute(CREATE_DATES)
    cur.execute(CREATE_CUM_RETURNS)
    cur.execute(CREATE_MISC_MARKET)


def populate_entities(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Insert rows into `entities` and return a mapping name->id."""
    cur.executemany("INSERT OR IGNORE INTO entities (name, category) VALUES (?, ?);", ENTITY_DEFS)
    cur.execute("SELECT id, name FROM entities;")
    return {name: _id for _id, name in cur.fetchall()}


def populate_dates(cur: sqlite3.Cursor, all_dates: List[str]) -> Dict[str, int]:
    """Insert rows into `dates` and return a mapping date_text->id."""
    date_rows = []
    for d in all_dates:
        y, m, da = parse_date_components(d)
        date_rows.append((d, y, m, da))
    cur.executemany(
        "INSERT OR IGNORE INTO dates (date_text, year, month, day) VALUES (?, ?, ?, ?);",
        date_rows,
    )
    cur.execute("SELECT id, date_text FROM dates;")
    return {dt: _id for _id, dt in cur.fetchall()}


def populate_cumulative_returns(cur: sqlite3.Cursor, entity_map: Dict[str, int], date_map: Dict[str, int]):
    rows = []
    # factual data
    for entity, records in FACTUAL_DATA.items():
        for date_str, val in records:
            rows.append((entity_map[entity], date_map[date_str], val))
    # noise data
    for entity, records in NOISE_DATA.items():
        for date_str, val in records:
            # ensure date exists (some noise dates might be new)
            if date_str not in date_map:
                y, m, da = parse_date_components(date_str)
                cur.execute("INSERT OR IGNORE INTO dates (date_text, year, month, day) VALUES (?, ?, ?, ?);", (date_str, y, m, da))
                cur.execute("SELECT id FROM dates WHERE date_text=?;", (date_str,))
                date_map[date_str] = cur.fetchone()[0]
            rows.append((entity_map[entity], date_map[date_str], val))
    cur.executemany(
        "INSERT OR IGNORE INTO cumulative_returns (entity_id, date_id, cumulative_value) VALUES (?, ?, ?);",
        rows,
    )


def populate_misc_market(cur: sqlite3.Cursor, date_map: Dict[str, int]):
    """Insert irrelevant market data rows."""
    misc_rows = []
    for date_text, date_id in date_map.items():
        # fabricate some unrelated index values
        misc_rows.append((date_id, "VIX", round(random.uniform(10, 40), 2)))
        misc_rows.append((date_id, "US10Y", round(random.uniform(1.0, 3.5), 2)))
    cur.executemany(
        "INSERT OR IGNORE INTO misc_market_data (date_id, index_name, value) VALUES (?, ?, ?);",
        misc_rows,
    )


# Main entry ----------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        # Drop existing tables to ensure repeatability
        cur.executescript("""
            DROP TABLE IF EXISTS misc_market_data;
            DROP TABLE IF EXISTS cumulative_returns;
            DROP TABLE IF EXISTS dates;
            DROP TABLE IF EXISTS entities;
        """)
        create_schema(cur)

        # Derive the superset of dates
        all_dates: List[str] = set()
        for records in FACTUAL_DATA.values():
            all_dates.update(d for d, _ in records)
        for records in NOISE_DATA.values():
            all_dates.update(d for d, _ in records)
        all_dates = sorted(all_dates, key=lambda s: datetime.datetime.strptime(s.title(), "%B %d %Y"))

        entity_map = populate_entities(cur)
        date_map = populate_dates(cur, list(all_dates))
        populate_cumulative_returns(cur, entity_map, date_map)
        populate_misc_market(cur, date_map)

        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
