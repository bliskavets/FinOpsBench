import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
This augmented synthetic-database generator creates a richer schema than the
minimal one.  The original problem can *still* be solved through the data we
insert – it is just distributed across multiple tables and mixed with
irrelevant (distractor) information so that an agent must choose the right
path/tools.
"""

###############################################################################
# Helpers                                                                      
###############################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

###############################################################################
# Schema initialization                                                        
###############################################################################

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Master list of entities (indexes, companies, etc.)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS entities (
            entity_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT NOT NULL              -- e.g. "company", "index"
        );
        """
    )

    # Yearly price/return series – references entities table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS price_history (
            entity_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (entity_id, year),
            FOREIGN KEY (entity_id) REFERENCES entities(entity_id)
        );
        """
    )

    # Additional (distractor) tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividend_history (
            entity_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            dividend    REAL    NOT NULL,
            PRIMARY KEY (entity_id, year),
            FOREIGN KEY (entity_id) REFERENCES entities(entity_id)
        );
        """
    )

    # Relationship table showing which companies comprise an index (purely noise
    # for our question but realistic)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS index_composition (
            index_id    INTEGER NOT NULL,
            component_id INTEGER NOT NULL,
            weight      REAL NOT NULL,
            PRIMARY KEY (index_id, component_id),
            FOREIGN KEY (index_id) REFERENCES entities(entity_id),
            FOREIGN KEY (component_id) REFERENCES entities(entity_id)
        );
        """
    )

    conn.commit()

###############################################################################
# Data population                                                              
###############################################################################

def populate_entities(conn: sqlite3.Connection) -> dict:
    """Insert a set of entities and return a mapping name -> id."""
    entities = [
        ("jpmorgan_chase", "company"),
        ("s&p_500_index", "index"),
        ("kbw_bank_index", "index"),
        ("s&p_financial_index", "index"),
        # Distractor companies and indices
        ("wells_fargo", "company"),
        ("citigroup", "company"),
        ("ftse_100_index", "index"),
        ("goldman_sachs", "company"),
    ]

    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO entities(name, category) VALUES(?, ?)", entities)
    conn.commit()

    # Build mapping
    cur.execute("SELECT entity_id, name FROM entities")
    return {row[1]: row[0] for row in cur.fetchall()}


def populate_price_history(conn: sqlite3.Connection, id_map: dict):
    """Insert the yearly price figures for all entities we care about.

    For non-essential entities we generate random but plausible numbers so that
    the DB looks realistic and less trivial.
    """
    data = []

    # Core data (needed for the answer)
    core_prices = {
        "jpmorgan_chase": {
            2013: 100.00,
            2014: 109.88,
            2015: 119.07,
            2016: 160.23,
            2017: 203.07,
            2018: 189.57,
        },
        "s&p_500_index": {
            2013: 100.00,
            2014: 113.68,
            2015: 115.24,
            2016: 129.02,
            2017: 157.17,
            2018: 150.27,
        },
    }
    for name, yearly in core_prices.items():
        for year, value in yearly.items():
            data.append((id_map[name], year, value))

    # Generate distractor price series for the other entities (2013-2018)
    other_entities = set(id_map.keys()) - set(core_prices.keys())
    rng = random.Random(42)
    for name in other_entities:
        base = rng.uniform(50, 150)
        for year in range(2013, 2019):
            # Random walk with small drift
            base = base * rng.uniform(0.9, 1.15)
            data.append((id_map[name], year, round(base, 2)))

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO price_history(entity_id, year, value) VALUES(?, ?, ?)",
        data,
    )
    conn.commit()


def populate_dividends(conn: sqlite3.Connection, id_map: dict):
    # Simple synthetic dividends, not used for the answer
    cur = conn.cursor()
    rng = random.Random(7)
    rows = []
    for entity_name in id_map:
        for year in range(2013, 2019):
            div = round(rng.uniform(0.5, 4.0), 2)
            rows.append((id_map[entity_name], year, div))
    cur.executemany(
        "INSERT OR REPLACE INTO dividend_history(entity_id, year, dividend) VALUES(?, ?, ?)",
        rows,
    )
    conn.commit()


def populate_index_composition(conn: sqlite3.Connection, id_map: dict):
    # Fill with random relationships – purely decorative
    cur = conn.cursor()
    rng = random.Random(123)
    index_ids = [id_map[n] for n in id_map if n.endswith("index")]
    company_ids = [id_map[n] for n in id_map if not n.endswith("index")]

    rows = []
    for idx in index_ids:
        sampled_components = rng.sample(company_ids, k=min(len(company_ids), 4))
        for comp in sampled_components:
            weight = rng.uniform(0.5, 5.0)
            rows.append((idx, comp, weight))

    cur.executemany(
        "INSERT OR REPLACE INTO index_composition(index_id, component_id, weight) VALUES(?, ?, ?)",
        rows,
    )
    conn.commit()

###############################################################################
# Main entry-point                                                             
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    # Ensure the parent directory exists
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing DB if present to start clean (idempotent for our CI runs)
    if out_path.exists():
        out_path.unlink()

    conn = create_connection(str(out_path))
    try:
        init_schema(conn)
        id_mapping = populate_entities(conn)
        populate_price_history(conn, id_mapping)
        populate_dividends(conn, id_mapping)
        populate_index_composition(conn, id_mapping)
    finally:
        conn.close()

    print(f"Synthetic augmented DB created at {out_path}")


if __name__ == "__main__":
    main()
