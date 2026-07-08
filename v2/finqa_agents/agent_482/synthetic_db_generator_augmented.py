import argparse
import random
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (Augmented Version – Step 5)
-------------------------------------------------------
This generator builds a *richer* SQLite schema than the minimal one produced in
`synthetic_db_generator.py`.  The additional tables/rows are **noise** designed
purely to make the reasoning path longer / more difficult for an autonomous
agent.

Schema
------
1.  items
        item_id     INTEGER  PK
        name        TEXT     UNIQUE NOT NULL

2.  yearly_balances
        balance_id  INTEGER  PK
        item_id     INTEGER  FK → items.item_id
        year        INTEGER  NOT NULL
        amount_mil  REAL     NOT NULL

3.  quarterly_balances (distractor – NOT needed for the answer)
        q_id        INTEGER  PK
        item_id     INTEGER  FK
        year        INTEGER  NOT NULL
        quarter     INTEGER  NOT NULL  -- 1-4
        amount_mil  REAL     NOT NULL

4.  currency_fx_rates (totally irrelevant)
        fx_id       INTEGER  PK
        year        INTEGER
        currency    TEXT
        rate_to_usd REAL

The correct answer can still be produced **solely** from the first two tables,
but extra unrelated rows/columns make the environment noisier.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"
TARGET_ITEM = "common shareholders 2019 equity"

# --- helpers -----------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_balances (
            balance_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id    INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            amount_mil REAL    NOT NULL,
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_balances (
            q_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id    INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            quarter    INTEGER NOT NULL,
            amount_mil REAL    NOT NULL,
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_fx_rates (
            fx_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER,
            currency    TEXT,
            rate_to_usd REAL
        );
        """
    )
    conn.commit()


def _insert_items(conn: sqlite3.Connection) -> dict:
    """Insert a bunch of item names and return a map name → item_id."""
    item_names = [
        TARGET_ITEM,
        "preferred stock",
        "retained earnings",
        "total assets",
        "total liabilities",
        "net revenues",
        "operating expenses",
        "tangible common equity",
    ]

    cur = conn.cursor()
    for name in item_names:
        cur.execute("INSERT OR IGNORE INTO items(name) VALUES (?)", (name,))
    conn.commit()

    cur.execute("SELECT item_id, name FROM items")
    return {name: item_id for item_id, name in cur.fetchall()}


def _insert_yearly_balances(conn: sqlite3.Connection, item_map: dict):
    """Populate yearly balances; only two rows are *critical* for the answer."""
    cur = conn.cursor()

    # 1.  Ground-truth rows needed for the task
    critical_rows = [
        (item_map[TARGET_ITEM], 2014, 73597.0),
        (item_map[TARGET_ITEM], 2013, 71267.0),
    ]

    # 2.  Add lots of irrelevant noise rows across various years/items
    noise_rows = []
    for name, item_id in item_map.items():
        for yr in range(2010, 2020):
            # Skip the two critical rows to avoid accidental overwrite
            if name == TARGET_ITEM and yr in (2014, 2013):
                continue
            amount = round(random.uniform(1000, 150000), 2)
            noise_rows.append((item_id, yr, amount))

    cur.executemany(
        "INSERT INTO yearly_balances(item_id, year, amount_mil) VALUES (?,?,?)",
        critical_rows + noise_rows,
    )
    conn.commit()


def _insert_quarterly_balances(conn: sqlite3.Connection, item_map: dict):
    cur = conn.cursor()
    rows = []
    for name, item_id in item_map.items():
        for yr in range(2012, 2016):
            for q in range(1, 5):
                amt = round(random.uniform(200, 40000), 2)
                rows.append((item_id, yr, q, amt))
    cur.executemany(
        "INSERT INTO quarterly_balances(item_id, year, quarter, amount_mil) VALUES (?,?,?,?)",
        rows,
    )
    conn.commit()


def _insert_fx_rates(conn: sqlite3.Connection):
    cur = conn.cursor()
    fx_rows = []
    for yr in range(2010, 2020):
        for ccy in ("EUR", "JPY", "GBP"):
            rate = round(random.uniform(0.6, 1.4), 4)
            fx_rows.append((yr, ccy, rate))
    cur.executemany(
        "INSERT INTO currency_fx_rates(year, currency, rate_to_usd) VALUES (?,?,?)",
        fx_rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

def main(db_path: str):
    # Ensure parent dir exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        _create_schema(conn)
        item_map = _insert_items(conn)
        _insert_yearly_balances(conn, item_map)
        _insert_quarterly_balances(conn, item_map)
        _insert_fx_rates(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Destination SQLite DB file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
