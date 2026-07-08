import argparse
import sqlite3
from typing import List, Tuple

"""
Augmented synthetic-database generator
-------------------------------------
This version introduces a small *dimensional* schema that makes it a bit harder
for an agent to immediately retrieve the cumulative-return value that is needed
for the task.  The baseline information (cumulative return indices for JKHY,
peer group, S&P 500) is preserved but it is spread across multiple tables and
mixed with additional, distractor data.

Schema overview
===============
1. groups
   • id   – surrogate primary key
   • name – canonical group name (unique)

2. group_aliases
   • alias     – alternative spelling (unique)
   • group_id  – FK → groups(id)

3. years
   • id   – surrogate primary key
   • year – calendar year (unique)

4. metrics
   • group_id   – FK → groups(id)
   • year_id    – FK → years(id)
   • metric     – e.g. "cum_return_base100", "dividend_yield", …
   • value      – REAL
   • PRIMARY KEY (group_id, year_id, metric)

Only the *cum_return_base100* metric is relevant for solving the question, but
we also inject a few irrelevant metrics to act as decoys.
"""

# ---------------------------------------------------------------------------
#  Hard-coded data that mirrors – and extends – the markdown table
# ---------------------------------------------------------------------------
CUMULATIVE_RETURNS: List[Tuple[str, int, float]] = [
    # (group_name, year, cumulative_return)
    ("jkhy", 2011, 100.00), ("jkhy", 2012, 116.62), ("jkhy", 2013, 161.33),
    ("jkhy", 2014, 206.53), ("jkhy", 2015, 228.24), ("jkhy", 2016, 312.11),

    ("peer group", 2011, 100.00), ("peer group", 2012, 107.65), ("peer group", 2013, 126.89),
    ("peer group", 2014, 174.28), ("peer group", 2015, 219.46), ("peer group", 2016, 251.24),

    ("s&p 500", 2011, 100.00), ("s&p 500", 2012, 105.45), ("s&p 500", 2013, 127.17),
    ("s&p 500", 2014, 158.46), ("s&p 500", 2015, 170.22), ("s&p 500", 2016, 177.02),

    # A few extra indices to make the DB look richer
    ("nasdaq composite", 2011, 100.00), ("nasdaq composite", 2012, 111.50),
    ("nasdaq composite", 2013, 140.75), ("nasdaq composite", 2014, 189.30),
]

# Some pointless dividend-yield values that act as noise (metric = "dividend_yield")
DIVIDEND_YIELDS: List[Tuple[str, int, float]] = [
    ("jkhy", 2011, 1.2), ("jkhy", 2012, 1.3), ("jkhy", 2013, 1.25),
    ("s&p 500", 2011, 2.05), ("s&p 500", 2012, 2.15), ("s&p 500", 2013, 1.95),
]

# Aliases help to hide the canonical group name
ALIASES = {
    "s&p 500": ["s and p 500", "standard & poor's 500", "s&p index"],
    "jkhy": ["jack henry", "jack henry & associates"],
    "peer group": ["software peer group"],
}

# ---------------------------------------------------------------------------
#  DDL helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS groups (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS group_aliases (
            alias     TEXT PRIMARY KEY,
            group_id  INTEGER NOT NULL REFERENCES groups(id)
        );

        CREATE TABLE IF NOT EXISTS years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS metrics (
            group_id  INTEGER NOT NULL REFERENCES groups(id),
            year_id   INTEGER NOT NULL REFERENCES years(id),
            metric    TEXT NOT NULL,
            value     REAL NOT NULL,
            PRIMARY KEY (group_id, year_id, metric)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
#  ETL helpers
# ---------------------------------------------------------------------------

def _get_or_create_id(conn: sqlite3.Connection, table: str, column: str, value) -> int:
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table} ({column}) VALUES (?);", (value,))
    conn.commit()
    return cur.lastrowid


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1) Insert group names + remember the mapping   {name → id}
    group_name_to_id = {}
    for name, _, _ in CUMULATIVE_RETURNS:
        if name not in group_name_to_id:
            gid = _get_or_create_id(conn, "groups", "name", name)
            group_name_to_id[name] = gid

    # 2) Insert aliases
    for canonical, alist in ALIASES.items():
        gid = group_name_to_id[canonical]
        for alias in alist:
            cur.execute("INSERT OR IGNORE INTO group_aliases(alias, group_id) VALUES(?, ?);", (alias, gid))

    # 3) Insert years and metrics (cum_return_base100)
    for name, year, value in CUMULATIVE_RETURNS:
        gid = group_name_to_id[name]
        yid = _get_or_create_id(conn, "years", "year", year)
        cur.execute(
            """
            INSERT OR REPLACE INTO metrics (group_id, year_id, metric, value)
            VALUES (?, ?, 'cum_return_base100', ?);
            """,
            (gid, yid, value),
        )

    # 4) Insert dividend yields (noise)
    for name, year, value in DIVIDEND_YIELDS:
        gid = group_name_to_id[name]
        yid = _get_or_create_id(conn, "years", "year", year)
        cur.execute(
            """
            INSERT OR REPLACE INTO metrics (group_id, year_id, metric, value)
            VALUES (?, ?, 'dividend_yield', ?);
            """,
            (gid, yid, value),
        )

    conn.commit()


# ---------------------------------------------------------------------------
#  Main entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination path for the SQLite DB file")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()