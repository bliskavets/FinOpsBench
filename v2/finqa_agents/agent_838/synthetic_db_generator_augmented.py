import argparse
import sqlite3
from pathlib import Path

"""Synthetic DB (augmented version)

Adds extra indirection, noise tables and additional – irrelevant – assets to make the
reasoning path longer.  Critical information needed to answer the target question is
still present (Citi cumulative-return figures for 2010-2015) but is now stored via an
`assets` lookup table and foreign-key relationship rather than a flat structure.
"""

# ---------------------------------------------------------------------------
# CONSTANT DATA  – CORE DATA REQUIRED FOR THE CORRECT ANSWER
# ---------------------------------------------------------------------------

CITI_RETURNS = [
    ("31-dec-2010", 100.00),
    ("30-dec-2011", 55.67),
    ("31-dec-2012", 83.81),
    ("31-dec-2013", 110.49),
    ("31-dec-2014", 114.83),
    ("31-dec-2015", 110.14),
]

SP500_RETURNS = [
    ("31-dec-2010", 100.00),
    ("30-dec-2011", 102.11),
    ("31-dec-2012", 118.45),
    ("31-dec-2013", 156.82),
    ("31-dec-2014", 178.28),
    ("31-dec-2015", 180.75),
]

SPFIN_RETURNS = [
    ("31-dec-2010", 100.00),
    ("30-dec-2011", 82.94),
    ("31-dec-2012", 106.84),
    ("31-dec-2013", 144.90),
    ("31-dec-2014", 166.93),
    ("31-dec-2015", 164.39),
]

# ---------------------------------------------------------------------------
# NOISE / DECOY DATA  – THESE ROWS ARE **NOT** NEEDED FOR THE ANSWER BUT
#                      WILL EXIST TO DISTRACT AN AGENTIC MODEL
# ---------------------------------------------------------------------------

dummy_assets = [
    ("AAPL", "Apple Inc.", "EQUITY"),
    ("MSFT", "Microsoft Corp.", "EQUITY"),
    ("GOLD", "Gold Spot", "COMMODITY"),
]

# Create some random-looking (but deterministic) cumulative return figures for the
# dummy assets so the DB appears realistic and non-trivial.
DUMMY_RETURNS = {
    "AAPL": [
        ("31-dec-2010", 100.00),
        ("31-dec-2011", 125.00),
        ("31-dec-2012", 150.30),
        ("31-dec-2013", 180.75),
        ("31-dec-2014", 205.42),
        ("31-dec-2015", 230.10),
    ],
    "MSFT": [
        ("31-dec-2010", 100.00),
        ("31-dec-2011", 115.50),
        ("31-dec-2012", 130.70),
        ("31-dec-2013", 155.20),
        ("31-dec-2014", 172.85),
        ("31-dec-2015", 196.40),
    ],
    "GOLD": [
        ("31-dec-2010", 100.00),
        ("31-dec-2011", 120.00),
        ("31-dec-2012", 110.00),
        ("31-dec-2013", 90.00),
        ("31-dec-2014", 95.00),
        ("31-dec-2015", 105.00),
    ],
}

# ---------------------------------------------------------------------------
# SCHEMA CREATION
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Safety first – start with a clean slate
    cur.execute("PRAGMA foreign_keys = OFF;")

    cur.executescript(
        """
        DROP TABLE IF EXISTS cumulative_returns;
        DROP TABLE IF EXISTS assets;
        DROP TABLE IF EXISTS calendar;  -- purely decorative, not used in tools
        """
    )

    # A decorative calendar table (not required for correct answer) — distractor
    cur.execute(
        """
        CREATE TABLE calendar (
            id INTEGER PRIMARY KEY,
            date TEXT UNIQUE NOT NULL,
            is_business_day INTEGER DEFAULT 1
        )
        """
    )

    # Master list of financial instruments
    cur.execute(
        """
        CREATE TABLE assets (
            id INTEGER PRIMARY KEY,
            symbol TEXT UNIQUE NOT NULL,
            name TEXT,
            asset_type TEXT  -- e.g. EQUITY / INDEX / COMMODITY
        )
        """
    )

    # Cumulative total return figures now reference the asset id instead of storing ticker directly
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            return_value REAL NOT NULL,
            FOREIGN KEY (asset_id) REFERENCES assets(id)
        )
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# DATA POPULATION HELPERS
# ---------------------------------------------------------------------------

def add_asset(conn: sqlite3.Connection, symbol: str, name: str, asset_type: str) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO assets(symbol, name, asset_type) VALUES (?, ?, ?)",
        (symbol, name, asset_type),
    )
    return cur.lastrowid


def populate_calendar(conn: sqlite3.Connection, date_list):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO calendar(date) VALUES (?)",
        [(d,) for d in date_list],
    )


def populate_returns(conn: sqlite3.Connection, asset_id: int, rows):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO cumulative_returns(asset_id, date, return_value) VALUES (?,?,?)",
        [(asset_id, d, v) for d, v in rows],
    )

# ---------------------------------------------------------------------------
# MAIN ENTRY POINT
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: Path):
    conn = sqlite3.connect(db_path)

    create_schema(conn)

    # ----------------------------------------------------------------------------
    # Insert core & noise assets
    # ----------------------------------------------------------------------------

    asset_ids = {}
    asset_ids["CITI"] = add_asset(conn, "CITI", "Citigroup Inc.", "EQUITY")
    asset_ids["SP500"] = add_asset(conn, "SP500", "S&P 500 Index", "INDEX")
    asset_ids["SP_FIN"] = add_asset(conn, "SP_FIN", "S&P Financials Index", "INDEX")

    # Noise assets
    for symbol, name, a_type in dummy_assets:
        asset_ids[symbol] = add_asset(conn, symbol, name, a_type)

    # ----------------------------------------------------------------------------
    # Calendar population (collect all dates we will need)
    # ----------------------------------------------------------------------------

    all_dates = set()
    for date, _ in CITI_RETURNS + SP500_RETURNS + SPFIN_RETURNS:
        all_dates.add(date)
    for sym, rows in DUMMY_RETURNS.items():
        for date, _ in rows:
            all_dates.add(date)

    populate_calendar(conn, all_dates)

    # ----------------------------------------------------------------------------
    # Insert cumulative return rows
    # ----------------------------------------------------------------------------

    populate_returns(conn, asset_ids["CITI"], CITI_RETURNS)
    populate_returns(conn, asset_ids["SP500"], SP500_RETURNS)
    populate_returns(conn, asset_ids["SP_FIN"], SPFIN_RETURNS)

    # Dummy asset returns
    for sym, rows in DUMMY_RETURNS.items():
        populate_returns(conn, asset_ids[sym], rows)

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file (will be overwritten if exists)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_augmented_database(db_path)


if __name__ == "__main__":
    main()
