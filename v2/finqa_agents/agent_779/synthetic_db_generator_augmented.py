import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

###############################################################
# Synthetic *augmented* finance database generator            #
# The goal is to keep the information required to solve the   #
# task intact, while enlarging the schema and adding "noise"   #
# that makes the environment harder for an agent to navigate. #
###############################################################

# ---------------------------------------------------------------------------
# 1. Canonical cumulative-return series that drive the ground-truth answer
# ---------------------------------------------------------------------------
RAW_CUMULATIVE_RETURNS = [
    ("2006-03-31", 100.00, 100.00),  # (date, abiomed, nasdaq composite)
    ("2007-03-31", 105.89, 103.50),
    ("2008-03-31", 101.86, 97.41),
    ("2009-03-31", 37.98, 65.33),
    ("2010-03-31", 80.00, 102.49),
    ("2011-03-31", 112.64, 118.86),  # latest – used for the answer
]

# For simplicity we will equate “price” on the quarter-end dates to the
# cumulative return value.  That way the cumulative return figures stay
# consistent even if somebody decides to recompute them from price data.

# ---------------------------------------------------------------------------
# 2. Auxiliary / distracting data definitions
# ---------------------------------------------------------------------------
SECTORS = {
    1: "Medical Equipment",
    2: "Broad Market Index",
    3: "Biotechnology",
    4: "Semiconductors",
}

# The two real protagonists of the task get fixed IDs = 101 and 102.
COMPANY_CORE = {
    101: ("abiomed inc", 1, 0),   # (name, sector_id, is_index boolean)
    102: ("nasdaq composite index", 2, 1),
}

# Generate 10 irrelevant noise companies.
random.seed(42)
COMPANY_NOISE = {}
for cid in range(200, 210):
    name = f"noise corp {cid}"
    sector_id = random.choice(list(SECTORS.keys()))
    is_index = 0
    COMPANY_NOISE[cid] = (name, sector_id, is_index)

COMPANIES = {**COMPANY_CORE, **COMPANY_NOISE}

# ---------------------------------------------------------------------------
# 3. Helper functions
# ---------------------------------------------------------------------------

def daterange(start: datetime, end: datetime, step_days: int = 30):
    """Yield dates spaced roughly `step_days` apart (inclusive of start & end)."""
    current = start
    while current <= end:
        yield current
        current += timedelta(days=step_days)


def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE sectors (
            sector_id    INTEGER PRIMARY KEY,
            sector_name  TEXT NOT NULL UNIQUE
        );

        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL UNIQUE,
            sector_id    INTEGER NOT NULL,
            is_index     INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (sector_id) REFERENCES sectors(sector_id)
        );

        -- Quarter-end cumulative total returns (the canonical data used to
        -- answer the question.)
        CREATE TABLE cumulative_returns (
            company_id      INTEGER NOT NULL,
            report_date     TEXT    NOT NULL,
            cumulative_return REAL NOT NULL,
            PRIMARY KEY (company_id, report_date),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        -- Daily / monthly price history – acts as noise.
        CREATE TABLE price_history (
            company_id  INTEGER NOT NULL,
            price_date  TEXT    NOT NULL,
            closing_price REAL NOT NULL,
            PRIMARY KEY (company_id, price_date),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        -- Dividend payments – more noise.
        CREATE TABLE dividends (
            company_id     INTEGER NOT NULL,
            dividend_date  TEXT    NOT NULL,
            dividend_amount REAL NOT NULL,
            PRIMARY KEY (company_id, dividend_date),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )
    con.commit()


def populate_reference_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Insert sectors
    cur.executemany(
        "INSERT INTO sectors(sector_id, sector_name) VALUES (?, ?);",
        SECTORS.items(),
    )

    # Insert companies
    cur.executemany(
        "INSERT INTO companies(company_id, company_name, sector_id, is_index) VALUES (?, ?, ?, ?);",
        [ (cid, *vals) for cid, vals in COMPANIES.items() ],
    )

    # Insert canonical cumulative returns for Abiomed & Nasdaq Composite
    rows = []
    for date_str, abiomed_val, nasdaq_val in RAW_CUMULATIVE_RETURNS:
        rows.append((101, date_str, abiomed_val))
        rows.append((102, date_str, nasdaq_val))

    # Noise companies get synthetic cumulative returns that do NOT matter.
    for cid in COMPANY_NOISE:
        base = random.uniform(80, 120)
        for date_str, *_ in RAW_CUMULATIVE_RETURNS:
            noise_ret = base * random.uniform(0.5, 1.5)
            rows.append((cid, date_str, round(noise_ret, 2)))

    cur.executemany(
        "INSERT INTO cumulative_returns(company_id, report_date, cumulative_return) VALUES (?, ?, ?);",
        rows,
    )

    # ---------------------------------------------------------------------
    # Price history generation
    # ---------------------------------------------------------------------
    start = datetime.strptime("2006-03-31", "%Y-%m-%d")
    end   = datetime.strptime("2011-03-31", "%Y-%m-%d")

    price_rows = []
    # For abiomed & nasdaq composite – match the canonical quarterly values;
    # linearly interpolate monthly in between.
    quarter_lookup_abiomed = {d: v for d, v, _ in RAW_CUMULATIVE_RETURNS}
    quarter_lookup_nasdaq  = {d: v for d, _, v in RAW_CUMULATIVE_RETURNS}

    for date in daterange(start, end, 30):
        date_str = date.strftime("%Y-%m-%d")
        # Determine rough position between quarters
        # For simplicity we just pick the latest known quarter ≤ date
        prev_qtr_dates = [q for q in quarter_lookup_abiomed if q <= date_str]
        if prev_qtr_dates:
            anchor = max(prev_qtr_dates)
            abiomed_price = quarter_lookup_abiomed[anchor]
            nasdaq_price  = quarter_lookup_nasdaq[anchor]
        else:
            abiomed_price = nasdaq_price = 100.0
        price_rows.append((101, date_str, abiomed_price))
        price_rows.append((102, date_str, nasdaq_price))

    # Noise companies get random walk prices
    for cid in COMPANY_NOISE:
        price = random.uniform(10, 200)
        for date in daterange(start, end, 30):
            date_str = date.strftime("%Y-%m-%d")
            price *= random.uniform(0.95, 1.05)
            price_rows.append((cid, date_str, round(price, 2)))

    cur.executemany(
        "INSERT INTO price_history(company_id, price_date, closing_price) VALUES (?, ?, ?);",
        price_rows,
    )

    # Minimal dividend entries (mostly zeros) to create extra tables.
    dividend_rows = []
    for cid in [101, 102, *COMPANY_NOISE.keys()]:
        # One dividend per year, maybe zero for indexes
        for year in range(2006, 2012):
            amount = 0.0 if COMPANIES[cid][2] else round(random.uniform(0, 1), 2)
            dividend_rows.append((cid, f"{year}-12-15", amount))
    cur.executemany(
        "INSERT INTO dividends(company_id, dividend_date, dividend_amount) VALUES (?, ?, ?);",
        dividend_rows,
    )
    con.commit()

# ---------------------------------------------------------------------------
# 4. CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    con = sqlite3.connect(str(db_path))
    try:
        create_schema(con)
        populate_reference_data(con)
    finally:
        con.close()

    print(f"Augmented synthetic finance database created at {db_path}")


if __name__ == "__main__":
    main()
