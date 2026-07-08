import argparse
import os
import random
import sqlite3
from datetime import datetime

# ---------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# ---------------------------------------------------------------------------
# This *augmented* version of the generator purposefully creates a richer,
# more convoluted schema than the basic generator.  The relevant UPS data are
# still present, but they live among distracting tables/rows that should make
# tool-selection and multi-hop reasoning harder for an agent.
# ---------------------------------------------------------------------------
# SCHEMA OVERVIEW
#   sectors              – sector/industry lookup
#   companies            – actual companies & benchmarks (indices are treated
#                          like companies so that price history is uniform)
#   trading_days         – calendar dimension table (one row per date)
#   prices               – closing prices per company per trading day
#   dividends            – *irrelevant* to the current question; included to
#                          increase schema complexity
#   split_events         – *irrelevant* stock-split records (more noise)
# ---------------------------------------------------------------------------

SECTORS = [
    ("Industrials",),
    ("Consumer Discretionary",),
    ("Index",),
]

COMPANIES_SPEC = [
    #  name,                             ticker, sector_name
    ("United Parcel Service Inc.",       "UPS",  "Industrials"),
    ("FedEx Corporation",                "FDX",  "Industrials"),
    ("Amazon.com Inc.",                  "AMZN", "Consumer Discretionary"),
    # Treat indices as pseudo-companies so their price time-series fit the
    # same dimensional model.  (Sector = "Index")
    ("S&P 500 Index",                    "SPX",  "Index"),
    ("Dow Jones Transportation Average", "DJTA", "Index"),
]

# Original year-end prices for the three series that matter
UPS_PRICES = {
    "2004-12-31": 100.00,
    "2005-12-31": 89.49,
    "2006-12-31": 91.06,
    "2007-12-31": 87.88,
    "2008-12-31": 70.48,
    "2009-12-31": 75.95,
}

SP500_PRICES = {
    "2004-12-31": 100.00,
    "2005-12-31": 104.91,
    "2006-12-31": 121.48,
    "2007-12-31": 128.15,
    "2008-12-31": 80.74,
    "2009-12-31": 102.11,
}

DJTA_PRICES = {
    "2004-12-31": 100.00,
    "2005-12-31": 111.65,
    "2006-12-31": 122.61,
    "2007-12-31": 124.35,
    "2008-12-31": 97.72,
    "2009-12-31": 115.88,
}

# Irrelevant (noise) price generators ---------------------------------------

def _generate_noise_prices(start_year=2003, end_year=2010, base=50, drift=0.08):
    """Return dict of ISO-date-strings → price with random walk."""
    price_map = {}
    current = base
    for yr in range(start_year, end_year + 1):
        current *= 1 + random.uniform(-drift, drift)
        price_map[f"{yr}-12-31"] = round(current, 2)
    return price_map

FDX_PRICES = _generate_noise_prices(base=70)
AMZN_PRICES = _generate_noise_prices(base=40, drift=0.15)

COMPANY_PRICE_SERIES = {
    "UPS": UPS_PRICES,
    "FDX": FDX_PRICES,
    "AMZN": AMZN_PRICES,
    "SPX": SP500_PRICES,
    "DJTA": DJTA_PRICES,
}

# Dividend noise (completely irrelevant) -------------------------------------

def _fake_dividend_rows(company_id, years):
    rows = []
    for yr in years:
        rows.append((company_id, f"{yr}-03-31", round(random.uniform(0.2, 1.5), 2)))
        rows.append((company_id, f"{yr}-06-30", round(random.uniform(0.2, 1.5), 2)))
        rows.append((company_id, f"{yr}-09-30", round(random.uniform(0.2, 1.5), 2)))
        rows.append((company_id, f"{yr}-12-31", round(random.uniform(0.2, 1.5), 2)))
    return rows

# Split events noise ---------------------------------------------------------
SPLIT_EVENTS = [
    # (ticker, ex_date, ratio)
    ("AMZN", "2005-09-02", "2:1"),
    ("FDX", "2006-05-15", "3:2"),
]

# ---------------------------------------------------------------------------
# Build DB
# ---------------------------------------------------------------------------

def build_db(path: str):
    # Re-create deterministically for idempotency and test repeatability.
    if os.path.exists(path):
        os.remove(path)

    # Slightly reduce randomness determinism for tests
    random.seed(42)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Sectors
    cur.execute("""
        CREATE TABLE sectors(
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
    """)

    # Companies (indices included)
    cur.execute("""
        CREATE TABLE companies(
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            ticker     TEXT NOT NULL UNIQUE,
            sector_id  INTEGER,
            FOREIGN KEY(sector_id) REFERENCES sectors(id)
        );
    """)

    # Calendar dimension
    cur.execute("""
        CREATE TABLE trading_days(
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            date   TEXT NOT NULL UNIQUE,   -- ISO YYYY-MM-DD
            year   INTEGER NOT NULL,
            quarter INTEGER NOT NULL
        );
    """)

    # Prices fact table
    cur.execute("""
        CREATE TABLE prices(
            company_id     INTEGER NOT NULL,
            trading_day_id INTEGER NOT NULL,
            close_price    REAL    NOT NULL,
            PRIMARY KEY(company_id, trading_day_id),
            FOREIGN KEY(company_id) REFERENCES companies(id),
            FOREIGN KEY(trading_day_id) REFERENCES trading_days(id)
        );
    """)

    # Extra noise tables -----------------------------------------------------
    cur.execute("""
        CREATE TABLE dividends(
            company_id INTEGER NOT NULL,
            ex_date    TEXT    NOT NULL,
            amount     REAL    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
    """)

    cur.execute("""
        CREATE TABLE split_events(
            company_id INTEGER NOT NULL,
            ex_date    TEXT    NOT NULL,
            ratio      TEXT    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
    """)

    # Populate sectors -------------------------------------------------------
    sector_id_map = {}
    for (sector_name,) in SECTORS:
        cur.execute("INSERT INTO sectors(name) VALUES (?)", (sector_name,))
        sector_id_map[sector_name] = cur.lastrowid

    # Populate companies -----------------------------------------------------
    company_id_map = {}
    for name, ticker, sector_name in COMPANIES_SPEC:
        cur.execute(
            "INSERT INTO companies(name, ticker, sector_id) VALUES (?,?,?)",
            (name, ticker, sector_id_map[sector_name]),
        )
        company_id_map[ticker] = cur.lastrowid

    # Populate trading_days --------------------------------------------------
    all_dates = set()
    for series in COMPANY_PRICE_SERIES.values():
        all_dates.update(series.keys())
    # A few more random irrelevant dates (noise) ----------------------------
    for yr in range(2003, 2011):
        all_dates.add(f"{yr}-06-30")
        all_dates.add(f"{yr}-09-30")

    td_id_map = {}
    for date_str in sorted(all_dates):
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        year = dt.year
        quarter = (dt.month - 1) // 3 + 1
        cur.execute(
            "INSERT INTO trading_days(date, year, quarter) VALUES (?,?,?)",
            (date_str, year, quarter),
        )
        td_id_map[date_str] = cur.lastrowid

    # Populate prices --------------------------------------------------------
    price_rows = []
    for ticker, series in COMPANY_PRICE_SERIES.items():
        cid = company_id_map[ticker]
        for date_str, price in series.items():
            tdid = td_id_map[date_str]
            price_rows.append((cid, tdid, price))

    cur.executemany(
        "INSERT INTO prices(company_id, trading_day_id, close_price) VALUES (?,?,?)",
        price_rows,
    )

    # Populate dividends (noise) --------------------------------------------
    dividend_rows = []
    for ticker in ("UPS", "FDX", "AMZN"):
        cid = company_id_map[ticker]
        dividend_rows.extend(_fake_dividend_rows(cid, years=range(2004, 2010)))
    cur.executemany(
        "INSERT INTO dividends(company_id, ex_date, amount) VALUES (?,?,?)",
        dividend_rows,
    )

    # Populate split events (noise) -----------------------------------------
    split_rows = []
    for ticker, ex_date, ratio in SPLIT_EVENTS:
        split_rows.append((company_id_map[ticker], ex_date, ratio))
    cur.executemany(
        "INSERT INTO split_events(company_id, ex_date, ratio) VALUES (?,?,?)",
        split_rows,
    )

    # Finalise ---------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite path to write (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
