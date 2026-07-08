import argparse
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
#  Synthetic DB – *augmented* version (FIXED)
# ---------------------------------------------------------------------------
# We purposefully create a more relational schema that contains the data
# needed for the ROI computation together with additional (mostly irrelevant)
# noise so that an agent has to rely on the higher-level tools rather than
# raw SQL access.  The previous version threw a ``ValueError`` when creating
# dummy daily-price rows that spilled beyond the last day of December; this
# has now been fixed by using ``timedelta`` arithmetic instead of naive
# ``datetime.replace``.
# ---------------------------------------------------------------------------


# ---------------------------
#  SCHEMA CREATION HELPERS
# ---------------------------

def create_schema(conn: sqlite3.Connection):
    """Create a richer schema that normalises index meta-data and dates."""

    cur = conn.cursor()

    # 1. Dimension table for indices (benchmarks, peer groups, etc.)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS indices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT,           -- e.g. 'broad_market', 'peer_group', ...
            region      TEXT            -- arbitrary meta-data; *not* needed
        );
        """
    )

    # 2. Dimension table for the calendar / observation dates
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS date_dim (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            iso_date    TEXT UNIQUE NOT NULL,   -- YYYY-MM-DD
            year        INTEGER NOT NULL,
            month       INTEGER NOT NULL,
            day         INTEGER NOT NULL,
            quarter     INTEGER NOT NULL
        );
        """
    )

    # 3. Fact table recording the cumulative value of a hypothetical
    #    USD-100 investment in the given index as of the given date.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS index_cumulative_values (
            index_id        INTEGER NOT NULL,
            date_id         INTEGER NOT NULL,
            investment_val  REAL NOT NULL,
            PRIMARY KEY (index_id, date_id),
            FOREIGN KEY (index_id) REFERENCES indices(id),
            FOREIGN KEY (date_id)  REFERENCES date_dim(id)
        );
        """
    )

    # 4. Totally irrelevant table with daily closing prices for random tickers.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_prices (
            ticker      TEXT NOT NULL,
            trade_date  TEXT NOT NULL,
            close_px    REAL NOT NULL,
            volume      INTEGER,
            PRIMARY KEY (ticker, trade_date)
        );
        """
    )

    conn.commit()


# ---------------------------
#  DATA POPULATION UTILITIES
# ---------------------------

def _ensure_index(cur: sqlite3.Cursor, name: str, category: str = None, region: str = None) -> int:
    """Return the *id* for the given index, inserting if necessary."""
    cur.execute("SELECT id FROM indices WHERE name = ?", (name.lower(),))
    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute(
        "INSERT INTO indices(name, category, region) VALUES (?,?,?)",
        (name.lower(), category, region),
    )
    return cur.lastrowid


def _ensure_date(cur: sqlite3.Cursor, iso_date: str) -> int:
    """Return the *id* for the given ISO date string, inserting if necessary."""
    dt = datetime.strptime(iso_date, "%Y-%m-%d")
    cur.execute("SELECT id FROM date_dim WHERE iso_date = ?", (iso_date,))
    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute(
        """INSERT INTO date_dim(iso_date, year, month, day, quarter)
               VALUES (?,?,?,?,?)""",
        (
            iso_date,
            dt.year,
            dt.month,
            dt.day,
            (dt.month - 1) // 3 + 1,
        ),
    )
    return cur.lastrowid


# ---------------------------
#  CORE DATA FROM SCENARIO
# ---------------------------

def _scenario_cumulative_values() -> Dict[str, Dict[str, float]]:
    """Return a nested mapping {index_name -> {iso_date -> value}}."""
    return {
        "q": {
            "2013-05-09": 100.0,
            "2013-12-31": 110.0,
            "2014-12-31": 140.0,
            "2015-12-31": 163.0,
            "2016-12-31": 181.0,
        },
        "peer group": {
            "2013-05-09": 100.0,
            "2013-12-31": 116.0,
            "2014-12-31": 143.0,
            "2015-12-31": 151.0,
            "2016-12-31": 143.0,
        },
        "s&p 500": {
            "2013-05-09": 100.0,
            "2013-12-31": 114.0,
            "2014-12-31": 127.0,
            "2015-12-31": 126.0,
            "2016-12-31": 138.0,
        },
    }


# ---------------------------
#  DECOY / IRRELEVANT DATA
# ---------------------------

def _generate_decoy_daily_prices() -> List[Tuple[str, str, float, int]]:
    """Create some dummy rows for the *daily_prices* table.

    The previous implementation used ``datetime.replace`` which breaks when
    adding days that overflow the month.  We now use ``timedelta`` to avoid
    invalid dates.
    """

    tickers = ["AAPL", "MSFT", "GOOG", "AMZN", "SPX", "NDX"]
    base_date = datetime(2014, 12, 29)  # Monday, 29-Dec-2014
    rows = []
    for tkr in tickers:
        price = 100.0
        for i in range(5):  # generate 5 consecutive trading days
            d = base_date + timedelta(days=i)  # safe day increment
            iso = d.strftime("%Y-%m-%d")
            # Random-ish deterministic price swing (pure noise)
            price *= 1.0 + ((hash((tkr, i)) % 50 - 25) / 1000.0)
            rows.append((tkr, iso, round(price, 2), (hash(tkr + iso) % 1_000_000)))
    return rows


# ---------------------------
#  POPULATE FUNCTION
# ---------------------------

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1️⃣  Insert scenario-critical cumulative values.
    for idx_name, date_map in _scenario_cumulative_values().items():
        idx_id = _ensure_index(cur, idx_name, category="benchmark")
        for iso_date, val in date_map.items():
            date_id = _ensure_date(cur, iso_date)
            cur.execute(
                "INSERT OR REPLACE INTO index_cumulative_values(index_id, date_id, investment_val) VALUES (?,?,?)",
                (idx_id, date_id, val),
            )

    # 2️⃣  Add a couple of decoy indices with plausible numbers.
    decoy_indices = {
        "nasdaq composite": {
            "2013-05-09": 100.0,
            "2013-12-31": 120.0,
            "2014-12-31": 145.0,
            "2015-12-31": 155.0,
            "2016-12-31": 165.0,
        },
        "ftse 100": {
            "2013-05-09": 100.0,
            "2013-12-31": 107.0,
            "2014-12-31": 112.0,
            "2015-12-31": 102.0,
            "2016-12-31": 125.0,
        },
    }
    for idx_name, date_map in decoy_indices.items():
        idx_id = _ensure_index(cur, idx_name, category="broad_market", region="intl")
        for iso_date, val in date_map.items():
            date_id = _ensure_date(cur, iso_date)
            cur.execute(
                "INSERT OR IGNORE INTO index_cumulative_values(index_id, date_id, investment_val) VALUES (?,?,?)",
                (idx_id, date_id, val),
            )

    # 3️⃣  Insert daily price noise.
    cur.executemany(
        "INSERT OR IGNORE INTO daily_prices(ticker, trade_date, close_px, volume) VALUES (?,?,?,?)",
        _generate_decoy_daily_prices(),
    )

    conn.commit()


# ---------------------------
#  MAIN ENTRY POINT
# ---------------------------

def main():  # noqa: D401
    """Create the augmented SQLite DB with the richer schema and data."""
    parser = argparse.ArgumentParser(
        description="Create an augmented synthetic finance SQLite database with additional noise and normalised schema",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
