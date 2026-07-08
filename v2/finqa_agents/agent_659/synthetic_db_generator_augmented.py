import argparse
import os
import random
import sqlite3
from datetime import datetime
from typing import Dict

# -----------------------------------------------------------------------------
# Augmented Synthetic Database Generator (fixed version)
# -----------------------------------------------------------------------------
# Root-cause of previous crash:
#   The earlier, *simpler* generator created a table called `cumulative_returns`
#   with columns (id, entity, report_date, value).  In the augmented design we
#   renamed the columns to (entity_id, report_id, value). Because we used
#   `CREATE TABLE IF NOT EXISTS`, SQLite kept the **old** schema and the INSERT
#   statements that referenced `entity_id` failed.
#
# Fix strategy:
#   1.  Explicitly `DROP TABLE IF EXISTS` for every table we manage so the new
#       schema is guaranteed to take effect even if an old DB file is reused.
#   2.  Leave the rest of the logic unchanged.
# -----------------------------------------------------------------------------

GROUND_TRUTH: Dict[str, Dict[str, int]] = {
    "lkq corporation": {
        "2007-12-31": 100,
        "2008-12-31": 55,
        "2009-12-31": 93,
        "2010-12-31": 108,
        "2011-12-31": 143,
        "2012-12-31": 201,
    },
    "nasdaq stock market (u.s.) index": {
        "2007-12-31": 100,
        "2008-12-31": 59,
        "2009-12-31": 86,
        "2010-12-31": 100,
        "2011-12-31": 98,
        "2012-12-31": 114,
    },
    "peer group": {
        "2007-12-31": 100,
        "2008-12-31": 83,
        "2009-12-31": 100,
        "2010-12-31": 139,
        "2011-12-31": 187,
        "2012-12-31": 210,
    },
}

# Noise configuration ---------------------------------------------------------
RANDOM_SEED = 42
EXTRA_ENTITY_COUNT = 12
REPORT_DATES = [
    "2007-12-31",
    "2008-12-31",
    "2009-12-31",
    "2010-12-31",
    "2011-12-31",
    "2012-12-31",
]
random.seed(RANDOM_SEED)

# -----------------------------------------------------------------------------
# SQL – DROP then CREATE (so we always get the desired schema)
# -----------------------------------------------------------------------------
DDL = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS entity_to_peer_group;
DROP TABLE IF EXISTS cumulative_returns;
DROP TABLE IF EXISTS reports;
DROP TABLE IF EXISTS entities;

CREATE TABLE entities (
    entity_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    ticker      TEXT,
    category    TEXT
);

CREATE TABLE reports (
    report_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date TEXT NOT NULL UNIQUE  -- YYYY-MM-DD
);

CREATE TABLE cumulative_returns (
    entity_id   INTEGER NOT NULL,
    report_id   INTEGER NOT NULL,
    value       REAL NOT NULL,
    PRIMARY KEY (entity_id, report_id),
    FOREIGN KEY (entity_id) REFERENCES entities(entity_id) ON DELETE CASCADE,
    FOREIGN KEY (report_id) REFERENCES reports(report_id) ON DELETE CASCADE
);

CREATE TABLE entity_to_peer_group (
    entity_id       INTEGER NOT NULL,
    peer_group_id   INTEGER NOT NULL,
    PRIMARY KEY (entity_id, peer_group_id),
    FOREIGN KEY (entity_id) REFERENCES entities(entity_id) ON DELETE CASCADE,
    FOREIGN KEY (peer_group_id) REFERENCES entities(entity_id) ON DELETE CASCADE
);
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _insert_reports(cur):
    """Insert report dates and return a {date_str: report_id} mapping."""
    for date_str in REPORT_DATES:
        cur.execute("INSERT INTO reports (report_date) VALUES (?)", (date_str,))
    return {
        row[1]: row[0]
        for row in cur.execute("SELECT report_id, report_date FROM reports")
    }


def _insert_entity(cur, name: str, ticker: str = None, category: str = None):
    cur.execute(
        "INSERT INTO entities (name, ticker, category) VALUES (?,?,?)",
        (name.lower(), ticker, category),
    )
    return cur.lastrowid


def _populate_ground_truth(cur, report_id_map):
    for entity_name, date_dict in GROUND_TRUTH.items():
        eid = _insert_entity(cur, entity_name)
        for date_str, value in date_dict.items():
            rid = report_id_map[date_str]
            cur.execute(
                "INSERT INTO cumulative_returns (entity_id, report_id, value) VALUES (?,?,?)",
                (eid, rid, value),
            )
    # Map LKQ to its peer group
    lkq_id = cur.execute("SELECT entity_id FROM entities WHERE name=?", ("lkq corporation",)).fetchone()[0]
    pg_id = cur.execute("SELECT entity_id FROM entities WHERE name=?", ("peer group",)).fetchone()[0]
    cur.execute(
        "INSERT INTO entity_to_peer_group (entity_id, peer_group_id) VALUES (?,?)",
        (lkq_id, pg_id),
    )


def _generate_noise_entities(cur, report_id_map):
    for i in range(EXTRA_ENTITY_COUNT):
        name = f"fictional corp {i+1}"
        ticker = f"FC{i+1:02d}"
        category = random.choice(["automotive", "industrial", "retail", "tech"])
        eid = _insert_entity(cur, name, ticker, category)
        base = random.uniform(80, 120)
        cumulative = base
        for date_str in REPORT_DATES:
            pct_change = random.uniform(-0.25, 0.4)
            cumulative = max(10, cumulative * (1 + pct_change))
            rid = report_id_map[date_str]
            cur.execute(
                "INSERT INTO cumulative_returns (entity_id, report_id, value) VALUES (?,?,?)",
                (eid, rid, round(cumulative, 2)),
            )

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed)")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the DB will be written"
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        cur = conn.cursor()
        cur.executescript(DDL)

        report_id_map = _insert_reports(cur)
        _populate_ground_truth(cur, report_id_map)
        _generate_noise_entities(cur, report_id_map)

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
