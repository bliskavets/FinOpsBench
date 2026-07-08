import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# -----------------------------
# Helper data to seed the DB
# -----------------------------

# Core entities that matter for the answer
_CORE_ENTITIES = {
    "hum": {
        2012: 100,
        2013: 152,
        2014: 214,
        2015: 267,
        2016: 307,
        2017: 377,
    },
    "s&p 500": {
        2012: 100,
        2013: 132,
        2014: 150,
        2015: 153,
        2016: 171,
        2017: 208,
    },
    "peer group": {
        2012: 100,
        2013: 137,
        2014: 175,
        2015: 186,
        2016: 188,
        2017: 238,
    },
}

# Additional noise entities so that the agent faces a richer search space
_EXTRA_ENTITIES = {
    "nasdaq 100": {},
    "russell 2000": {},
    "dow jones industrial": {},
    "ftse 100": {},
}

# Years that will be randomly populated for the extra entities (including some irrelevant ones)
_ALL_YEARS = list(range(2010, 2021))
_RANDOM = random.Random(42)  # deterministic randomness for reproducibility

# -----------------------------------------------------------------------------
# DB generation functions
# -----------------------------------------------------------------------------

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS entities (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    category    TEXT DEFAULT 'index'
);

-- Stores yearly total return index values (base 100 at inception)
CREATE TABLE IF NOT EXISTS yearly_total_return (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id   INTEGER NOT NULL,
    year        INTEGER NOT NULL,
    total_value REAL    NOT NULL,
    UNIQUE (entity_id, year),
    FOREIGN KEY (entity_id) REFERENCES entities(id)
);

-- Irrelevant but realistic looking macro–economic indicators
CREATE TABLE IF NOT EXISTS macro_indicators (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    indicator_name  TEXT NOT NULL,
    date            TEXT NOT NULL,  -- YYYY-MM-DD
    value           REAL NOT NULL
);

-- Sentiment table (more irrelevant noise)
CREATE TABLE IF NOT EXISTS news_sentiment (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id   INTEGER NOT NULL,
    date        TEXT NOT NULL,
    sentiment   REAL NOT NULL,
    FOREIGN KEY (entity_id) REFERENCES entities(id)
);
"""


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the full (augmented) schema."""
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def insert_entities(conn: sqlite3.Connection, entities: List[str]) -> Dict[str, int]:
    """Insert entities and return mapping from entity name to generated id."""
    cur = conn.cursor()
    for name in entities:
        cur.execute(
            "INSERT OR IGNORE INTO entities(name) VALUES (?);",
            (name,),
        )
    conn.commit()

    # Build mapping name -> id
    cur.execute("SELECT id, name FROM entities;")
    return {name: eid for eid, name in cur.fetchall()}


def populate_core_returns(conn: sqlite3.Connection, entity_id_map: Dict[str, int]):
    """Insert the returns that are actually needed for the answer."""
    data: List[Tuple[int, int, float]] = []  # (entity_id, year, value)
    for ent_name, yearly in _CORE_ENTITIES.items():
        eid = entity_id_map[ent_name]
        for yr, val in yearly.items():
            data.append((eid, yr, float(val)))
    conn.executemany(
        "INSERT OR IGNORE INTO yearly_total_return(entity_id, year, total_value) VALUES (?,?,?);",
        data,
    )
    conn.commit()


def populate_noise_returns(conn: sqlite3.Connection, entity_id_map: Dict[str, int]):
    """Populate random returns for additional entities and extra, irrelevant years."""
    data: List[Tuple[int, int, float]] = []
    for ent_name in _EXTRA_ENTITIES.keys():
        eid = entity_id_map[ent_name]
        years = _RANDOM.sample(_ALL_YEARS, k=_RANDOM.randint(6, 11))
        base_val = _RANDOM.uniform(80, 120)
        increment = _RANDOM.uniform(5, 25)
        for i, year in enumerate(sorted(years)):
            value = base_val + i * increment + _RANDOM.uniform(-5, 5)
            data.append((eid, year, round(value, 2)))
    conn.executemany(
        "INSERT OR IGNORE INTO yearly_total_return(entity_id, year, total_value) VALUES (?,?,?);",
        data,
    )
    conn.commit()


def populate_macro_noise(conn: sqlite3.Connection):
    """Fill macro_indicators and news_sentiment tables with irrelevant rows."""
    cur = conn.cursor()

    # ---------------- Macro indicators ----------------
    macro_rows = []
    for year in _ALL_YEARS:
        macro_rows.append(("CPI", f"{year}-12-31", _RANDOM.uniform(100, 300)))
        macro_rows.append(("GDP_GROWTH", f"{year}-12-31", _RANDOM.uniform(-2, 6)))
    cur.executemany(
        "INSERT INTO macro_indicators(indicator_name, date, value) VALUES (?,?,?);",
        macro_rows,
    )

    # ---------------- News sentiment ----------------
    sentiment_rows = []
    entity_ids = [row[0] for row in cur.execute("SELECT id FROM entities;").fetchall()]
    for eid in entity_ids:
        for year in _ALL_YEARS:
            # Generate a random date within the year in YYYY-MM-DD format
            month = _RANDOM.randint(1, 12)
            day = _RANDOM.randint(1, 28)  # keep within 28 to avoid month length issues
            date = f"{year}-{month:02d}-{day:02d}"
            sentiment_rows.append((eid, date, _RANDOM.uniform(-1, 1)))
    cur.executemany(
        "INSERT INTO news_sentiment(entity_id, date, sentiment) VALUES (?,?,?);",
        sentiment_rows,
    )
    conn.commit()


# ----------------------------------------
# Main CLI entry point
# ----------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        # 1️⃣  Schema
        create_schema(conn)

        # 2️⃣  Entities (core + extra)
        all_entities = list(_CORE_ENTITIES.keys()) + list(_EXTRA_ENTITIES.keys())
        entity_id_map = insert_entities(conn, all_entities)

        # 3️⃣  Populate data
        populate_core_returns(conn, entity_id_map)
        populate_noise_returns(conn, entity_id_map)
        populate_macro_noise(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
