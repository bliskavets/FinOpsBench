import argparse
import sqlite3
from datetime import datetime, timedelta
import random

"""
Augmented Synthetic Finance DB Generator
=======================================
Compared with the minimal variant, the augmented database adds extra tables
and a significant amount of distracting / irrelevant data so that an agent has
more potential branches to traverse.

Schema
------
1. securities
       id            INTEGER  PK
       ticker        TEXT UNIQUE  -- e.g. "DISCA"
       full_name     TEXT         -- Discovery Communications Series A
       sector        TEXT

2. shareholder_returns
       id            INTEGER  PK
       security_id   INTEGER  FK -> securities.id
       date          TEXT ISO (YYYY-MM-DD)
       index_value   REAL        -- value of an initially‐normalised $100 stake

3. indices          (noise)
       id            INTEGER PK
       name          TEXT UNIQUE  -- e.g. "S&P 500"

4. index_constituents (noise)
       id            INTEGER PK
       index_id      INTEGER  FK -> indices.id
       security_id   INTEGER  FK -> securities.id
       start_date    TEXT
       end_date      TEXT NULL   -- NULL ⇒ still a member

5. corporate_actions (completely irrelevant noise)
       id            INTEGER PK
       security_id   INTEGER FK -> securities.id
       action_date   TEXT
       action_type   TEXT        -- e.g. "Dividend", "Split"
       description   TEXT

Only tables (1) and (2) are required to compute the answer, but the rest are
added to mis-lead or lengthen the tool-usage path.
"""

# ---------------------------------------------------------------------------
# Canonical dataset (same numeric values as the minimal db)
# ---------------------------------------------------------------------------
_SHARED_RETURNS = {
    "DISCA": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 216.60),
        ("2010-12-31", 294.49),
        ("2011-12-31", 289.34),
        ("2012-12-31", 448.31),
        ("2013-12-31", 638.56),
    ],
    "DISCB": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 207.32),
        ("2010-12-31", 287.71),
        ("2011-12-31", 277.03),
        ("2012-12-31", 416.52),
        ("2013-12-31", 602.08),
    ],
    "DISCK": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 198.06),
        ("2010-12-31", 274.01),
        ("2011-12-31", 281.55),
        ("2012-12-31", 436.89),
        ("2013-12-31", 626.29),
    ],
    "S&P 500": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 123.45),
        ("2010-12-31", 139.23),
        ("2011-12-31", 139.23),
        ("2012-12-31", 157.90),
        ("2013-12-31", 204.63),
    ],
    "PEER GROUP": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 151.63),
        ("2010-12-31", 181.00),
        ("2011-12-31", 208.91),
        ("2012-12-31", 286.74),
        ("2013-12-31", 454.87),
    ],
}

# ---------------------------------------------------------------------------
# Misc helpers
# ---------------------------------------------------------------------------

def _build_core_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS shareholder_returns;
        DROP TABLE IF EXISTS securities;
        DROP TABLE IF EXISTS indices;
        DROP TABLE IF EXISTS index_constituents;
        DROP TABLE IF EXISTS corporate_actions;

        CREATE TABLE securities (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker      TEXT UNIQUE NOT NULL,
            full_name   TEXT NOT NULL,
            sector      TEXT
        );

        CREATE TABLE shareholder_returns (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            security_id  INTEGER NOT NULL,
            date         TEXT NOT NULL,
            index_value  REAL NOT NULL,
            FOREIGN KEY (security_id) REFERENCES securities(id)
        );

        CREATE TABLE indices (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE index_constituents (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id     INTEGER NOT NULL,
            security_id  INTEGER NOT NULL,
            start_date   TEXT NOT NULL,
            end_date     TEXT,
            FOREIGN KEY(index_id) REFERENCES indices(id),
            FOREIGN KEY(security_id) REFERENCES securities(id)
        );

        CREATE TABLE corporate_actions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            security_id  INTEGER NOT NULL,
            action_date  TEXT NOT NULL,
            action_type  TEXT NOT NULL,
            description  TEXT,
            FOREIGN KEY(security_id) REFERENCES securities(id)
        );
        """
    )


def _insert_securities(cur: sqlite3.Cursor) -> dict:
    """Insert securities and return mapping ticker -> id."""
    mapping = {}
    for ticker in _SHARED_RETURNS.keys():
        full_name = f"{ticker} Corporation" if ticker != "S&P 500" and ticker != "PEER GROUP" else ticker
        sector = random.choice(["Media", "Technology", "Consumer", "Utilities"])
        cur.execute(
            "INSERT INTO securities (ticker, full_name, sector) VALUES (?, ?, ?)",
            (ticker, full_name, sector),
        )
        mapping[ticker] = cur.lastrowid

    # Add some completely irrelevant extra securities for noise
    extra_tickers = [f"NOISE{i}" for i in range(1, 21)]
    for tk in extra_tickers:
        full_name = f"Noise Corporation {tk}"
        sector = random.choice(["Energy", "Healthcare", "Financial"])
        cur.execute(
            "INSERT INTO securities (ticker, full_name, sector) VALUES (?, ?, ?)",
            (tk, full_name, sector),
        )
        mapping[tk] = cur.lastrowid

        # Generate meaningless return series for these noise securities
        _populate_random_returns(cur, mapping[tk])

    return mapping


def _populate_core_returns(cur: sqlite3.Cursor, sec_map: dict):
    for ticker, rows in _SHARED_RETURNS.items():
        sec_id = sec_map[ticker]
        for dt_str, val in rows:
            cur.execute(
                "INSERT INTO shareholder_returns (security_id, date, index_value) VALUES (?, ?, ?)",
                (sec_id, dt_str, val),
            )


def _populate_random_returns(cur: sqlite3.Cursor, security_id: int):
    """Insert a random 10-year worth of fake year-end returns centred around 100."""
    base_year = 2004
    value = random.uniform(50, 150)
    for yr in range(base_year, base_year + 10):
        value *= random.uniform(0.8, 1.25)
        cur.execute(
            "INSERT INTO shareholder_returns (security_id, date, index_value) VALUES (?, ?, ?)",
            (security_id, f"{yr}-12-31", round(value, 2)),
        )


def _populate_indices_and_constituents(cur: sqlite3.Cursor, sec_map: dict):
    indices = ["S&P 500", "MEDIA INDEX", "TECH TOP 50"]
    idx_map = {}
    for idx in indices:
        cur.execute("INSERT INTO indices (name) VALUES (?)", (idx,))
        idx_map[idx] = cur.lastrowid

    # Map DISCA etc. to MEDIA INDEX; everything to S&P 500 for distraction
    media_members = ["DISCA", "DISCB", "DISCK"]

    for ticker, sec_id in sec_map.items():
        # Everyone goes into S&P 500 for entire period
        cur.execute(
            "INSERT INTO index_constituents (index_id, security_id, start_date) VALUES (?, ?, ?)",
            (idx_map["S&P 500"], sec_id, "2000-01-01"),
        )
        if ticker in media_members:
            cur.execute(
                "INSERT INTO index_constituents (index_id, security_id, start_date) VALUES (?, ?, ?)",
                (idx_map["MEDIA INDEX"], sec_id, "2005-01-01"),
            )


def _populate_corporate_actions(cur: sqlite3.Cursor, sec_map: dict):
    action_types = ["Dividend", "Split", "Buyback Announcement"]
    for ticker in ["DISCA", "DISCB", "DISCK"]:
        sec_id = sec_map[ticker]
        for year in range(2009, 2014):
            cur.execute(
                "INSERT INTO corporate_actions (security_id, action_date, action_type, description) VALUES (?, ?, ?, ?)",
                (
                    sec_id,
                    f"{year}-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
                    random.choice(action_types),
                    f"Random {action_types[0]} for {ticker} in {year}",
                ),
            )

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def build_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _build_core_tables(cur)
    security_id_map = _insert_securities(cur)
    _populate_core_returns(cur, security_id_map)
    _populate_indices_and_constituents(cur, security_id_map)
    _populate_corporate_actions(cur, security_id_map)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance sqlite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite DB to create")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic DB built at {args.output}")


if __name__ == "__main__":
    main()
