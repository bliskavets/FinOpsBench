import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple
import random
import itertools

# ---------------------------------------------------------------------------
# Helper data (static part coming from the scenario)
# ---------------------------------------------------------------------------

SCENARIO_STOCK_DATA: List[Tuple[str, str, float]] = [
    ("DISCA", "2008-09-18", 100.00),
    ("DISCA", "2008-09-30", 103.19),
    ("DISCA", "2008-12-31", 102.53),
    ("DISCB", "2008-09-18", 100.00),
    ("DISCB", "2008-09-30", 105.54),
    ("DISCB", "2008-12-31", 78.53),
    ("DISCK", "2008-09-18", 100.00),
    ("DISCK", "2008-09-30", 88.50),
    ("DISCK", "2008-12-31", 83.69),
]

SCENARIO_INDEX_DATA: List[Tuple[str, str, float]] = [
    ("S&P 500", "2008-09-18", 100.00),
    ("S&P 500", "2008-09-30", 96.54),
    ("S&P 500", "2008-12-31", 74.86),
    ("Peer Group", "2008-09-18", 100.00),
    ("Peer Group", "2008-09-30", 92.67),
    ("Peer Group", "2008-12-31", 68.79),
]

# Extra noise: some unrelated tickers & dates to increase search space
EXTRA_STOCKS = [
    "XYZ1", "FOO", "BAR", "BAZ", "QUX", "ACME"
]

EXTRA_DATES = [
    "2008-10-15", "2009-01-31", "2009-03-31", "2010-12-31"
]

random.seed(42)  # deterministic noise generation


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old objects (if any) ------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS stock_index_values;
        DROP TABLE IF EXISTS stocks;
        DROP TABLE IF EXISTS market_indices;
        DROP TABLE IF EXISTS market_index_values;
        """
    )

    # Schema ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE stocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT UNIQUE NOT NULL,
            description TEXT,
            series TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_index_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_id INTEGER NOT NULL,
            price_date TEXT NOT NULL,  -- YYYY-MM-DD
            cumulative_value REAL NOT NULL,
            FOREIGN KEY (stock_id) REFERENCES stocks(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE market_indices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE market_index_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id INTEGER NOT NULL,
            price_date TEXT NOT NULL,
            cumulative_value REAL NOT NULL,
            FOREIGN KEY (index_id) REFERENCES market_indices(id)
        )
        """
    )

    # Populate stocks ---------------------------------------------------------
    core_stocks = [("DISCA", "Discovery Series A", "Series A"),
                   ("DISCB", "Discovery Series B", "Series B"),
                   ("DISCK", "Discovery Series C", "Series C")]
    noise_stocks = [(sym, f"Synthetic noise stock {sym}", None) for sym in EXTRA_STOCKS]

    for sym, desc, series in itertools.chain(core_stocks, noise_stocks):
        cur.execute(
            "INSERT INTO stocks (symbol, description, series) VALUES (?, ?, ?)",
            (sym, desc, series),
        )

    # Helper to map symbol->id
    cur.execute("SELECT id, symbol FROM stocks")
    stock_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert scenario data ----------------------------------------------------
    for symbol, dt, val in SCENARIO_STOCK_DATA:
        stock_id = stock_id_map[symbol]
        cur.execute(
            "INSERT INTO stock_index_values (stock_id, price_date, cumulative_value) VALUES (?, ?, ?)",
            (stock_id, dt, val),
        )

    # Insert random noise values --------------------------------------------
    for symbol in EXTRA_STOCKS:
        stock_id = stock_id_map[symbol]
        base = random.uniform(50, 150)  # arbitrary base
        for dt in EXTRA_DATES:
            drift = random.uniform(-20, 20)
            value = round(base + drift, 2)
            cur.execute(
                "INSERT INTO stock_index_values (stock_id, price_date, cumulative_value) VALUES (?, ?, ?)",
                (stock_id, dt, value),
            )

    # Populate market indices -------------------------------------------------
    indices = [
        ("S&P 500", "Standard & Poor's 500 Index"),
        ("Peer Group", "Peer group used in CD&A"),
        ("RUSSELL 2000", "Noise: another market index"),
    ]

    for name, desc in indices:
        cur.execute(
            "INSERT INTO market_indices (name, description) VALUES (?, ?)",
            (name, desc),
        )

    cur.execute("SELECT id, name FROM market_indices")
    index_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert scenario index values
    for idx_name, dt, val in SCENARIO_INDEX_DATA:
        idx_id = index_id_map[idx_name]
        cur.execute(
            "INSERT INTO market_index_values (index_id, price_date, cumulative_value) VALUES (?, ?, ?)",
            (idx_id, dt, val),
        )

    # Insert noise index values
    for dt in EXTRA_DATES:
        value = round(random.uniform(60, 140), 2)
        cur.execute(
            "INSERT INTO market_index_values (index_id, price_date, cumulative_value) VALUES (?, ?, ?)",
            (index_id_map["RUSSELL 2000"], dt, value),
        )

    # Finalize ----------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Augmented synthetic DB generator for the stock performance scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created/overwritten")
    args = parser.parse_args()

    build_database(Path(args.output))
