import argparse
import random
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

# -----------------------------------------------------------------------------
# IMPORTANT:  This *augmented* DB is intentionally more complex than the one
# created in `synthetic_db_generator.py`.  The extra tables, columns and noisy
# rows are there to increase the search space an autonomous agent must explore
# while still keeping the ground-truth answer accessible through a sensible
# multi-hop path.
# -----------------------------------------------------------------------------

# Deterministic randomness for reproducibility
random.seed(42)

# -----------------------------------------------------------------------------
# Canonical dates & values that matter for the ground-truth answer
# -----------------------------------------------------------------------------
DELPHI_SERIES = [
    ("2011-11-17", 100.00),
    ("2011-12-31", 100.98),
    ("2012-12-31", 179.33),
    ("2013-12-31", 285.81),
    ("2014-12-31", 350.82),
    ("2015-12-31", 418.67),
]

# We will sprinkle a handful of additional companies & indices with fake data
EXTRA_COMPANY_NAMES = [
    ("alpha industries", "ALPH", "Industrials"),
    ("beta motors corp.", "BMTR", "Automotive"),
    ("charlie financial group", "CHFG", "Financials"),
    ("delta health inc.", "DLTH", "Healthcare"),
]

INDEXES = [
    ("s&p 500", "SPX"),
    ("automotive supplier peer group", "AUTO_SUP"),
]

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _rand_price_series(start_dt: str, periods: int = 7) -> list[tuple[str, float]]:
    """Generate a random but monotonic-ish price series for distraction."""
    base = random.uniform(20, 150)
    dt = datetime.fromisoformat(start_dt)
    res = []
    for i in range(periods):
        adj = base * (1 + random.uniform(-0.05, 0.08))
        res.append((dt.strftime("%Y-%m-%d"), round(adj, 2)))
        base = adj  # carry forward to next step for monotonic behaviour
        dt += timedelta(days=365)
    return res

# -----------------------------------------------------------------------------
# Main DB creation routine
# -----------------------------------------------------------------------------

def create_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Sectors -------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE sectors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sector_name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Companies -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            ticker TEXT UNIQUE NOT NULL,
            sector_id INTEGER NOT NULL,
            FOREIGN KEY(sector_id) REFERENCES sectors(id)
        );
        """
    )

    # Market Indexes ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE market_indexes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            symbol TEXT UNIQUE NOT NULL
        );
        """
    )

    # Company daily/periodic closing prices ------------------------------
    cur.execute(
        """
        CREATE TABLE company_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            price_date TEXT NOT NULL,
            open REAL,        -- less important here, but adds noise
            close REAL NOT NULL,
            adjusted_close REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    # Index level prices --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE index_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id INTEGER NOT NULL,
            price_date TEXT NOT NULL,
            close REAL NOT NULL,
            FOREIGN KEY(index_id) REFERENCES market_indexes(id)
        );
        """
    )

    # Populate sectors table ---------------------------------------------
    sector_names = sorted({s for _, _, s in EXTRA_COMPANY_NAMES} | {"Automotive"})
    cur.executemany("INSERT INTO sectors(sector_name) VALUES (?)", [(s,) for s in sector_names])

    # Helper to fetch sector id quickly
    def sector_id(name: str) -> int:
        cur.execute("SELECT id FROM sectors WHERE sector_name = ?", (name,))
        return cur.fetchone()[0]

    # Insert Delphi Automotive PLC first (so its id is known later) ------
    delphi_sector_id = sector_id("Automotive")
    cur.execute(
        "INSERT INTO companies(name, ticker, sector_id) VALUES (?,?,?)",
        ("delphi automotive plc", "DLPH", delphi_sector_id),
    )

    # Insert extra companies ---------------------------------------------
    for cname, ticker, sector in EXTRA_COMPANY_NAMES:
        cur.execute(
            "INSERT OR IGNORE INTO companies(name, ticker, sector_id) VALUES (?,?,?)",
            (cname, ticker, sector_id(sector)),
        )

    # Insert market indexes ----------------------------------------------
    cur.executemany(
        "INSERT INTO market_indexes(name, symbol) VALUES (?,?)",
        INDEXES,
    )

    # Helper to fetch ids -------------------------------------------------
    def company_id(name: str) -> int:
        cur.execute("SELECT id FROM companies WHERE name = ?", (name,))
        return cur.fetchone()[0]

    def index_id(name: str) -> int:
        cur.execute("SELECT id FROM market_indexes WHERE name = ?", (name,))
        return cur.fetchone()[0]

    # Insert Delphi price series (truthful data) -------------------------
    delphi_id = company_id("delphi automotive plc")
    rows = [
        (delphi_id, d, None, v, v)  # open is None, close & adjusted_close identical
        for d, v in DELPHI_SERIES
    ]
    cur.executemany(
        "INSERT INTO company_prices(company_id, price_date, open, close, adjusted_close) VALUES (?,?,?,?,?)",
        rows,
    )

    # Insert noisy company price data ------------------------------------
    for cname, _, _ in EXTRA_COMPANY_NAMES:
        cid = company_id(cname)
        # Start date 2010-01-01 just to differ
        noise_series = _rand_price_series("2010-01-01")
        rows = [(cid, d, None, v, v) for d, v in noise_series]
        cur.executemany(
            "INSERT INTO company_prices(company_id, price_date, open, close, adjusted_close) VALUES (?,?,?,?,?)",
            rows,
        )

    # Insert fake index levels (for distraction) -------------------------
    for idx_name, _ in INDEXES:
        iid = index_id(idx_name)
        noise_series = _rand_price_series("2010-01-01")
        rows = [(iid, d, v) for d, v in noise_series]
        cur.executemany(
            "INSERT INTO index_prices(index_id, price_date, close) VALUES (?,?,?)",
            rows,
        )

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite database (will be overwritten).",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)

    print(f"Augmented synthetic finance database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
