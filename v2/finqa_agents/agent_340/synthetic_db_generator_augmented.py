import argparse
import sqlite3
from datetime import datetime, timedelta
import random

"""
Augmented Synthetic Database Generator for the financial scenario.
The database schema is intentionally more elaborate than the minimal one so
that an agent has to navigate through multiple tables to find the required
information.  Irrelevant data points and companies/indices are added as
potential distractions.

DB schema (simplified description)
----------------------------------
companies(
    id INTEGER PK,
    name TEXT UNIQUE NOT NULL,
    ticker TEXT,
    sector TEXT
)

measurement_dates(
    id INTEGER PK,
    date_iso TEXT UNIQUE NOT NULL,
    description TEXT            -- free-form (e.g., "Fiscal year ending …")
)

returns(
    id INTEGER PK,
    company_id INTEGER NOT NULL,
    date_id INTEGER NOT NULL,
    metric_type TEXT NOT NULL,  -- e.g., "cumulative_total" / "dividend_yield" / …
    value REAL NOT NULL,
    UNIQUE(company_id, date_id, metric_type),
    FOREIGN KEY(company_id) REFERENCES companies(id),
    FOREIGN KEY(date_id) REFERENCES measurement_dates(id)
)

Only the subset required to answer the target question (metric_type ==
"cumulative_total" for Apple Inc. on two specific dates) is strictly
necessary, but many decoy rows are inserted to increase complexity.
"""

# ---------------------------------------------------------------------------
#   SOURCE (GROUND-TRUTH) DATA FOR APPLE INC.
# ---------------------------------------------------------------------------
APPLE_CUMULATIVE_TOTAL = {
    "2007-09-30": 100.0,
    "2008-09-30": 74.0,
    "2009-09-30": 121.0,
    "2010-09-30": 185.0,
    "2011-09-30": 248.0,
    "2012-09-30": 437.0,
}

# ---------------------------------------------------------------------------
#   AUXILIARY DATA GENERATION HELPERS
# ---------------------------------------------------------------------------
OTHER_COMPANIES = [
    ("S&P 500", "^GSPC", "Broad Index"),
    ("S&P Computer Hardware", "SPHW", "Index"),
    ("Dow Jones US Technology", "DJUSTC", "Index"),
    ("Contoso Ltd.", "CTSO", "Software"),
    ("Fabrikam Corp.", "FBKM", "Hardware"),
    ("Globex Inc.", "GLBX", "Services"),
]

# We will create measurement dates from 2005-09-30 through 2014-09-30 (every
# fiscal year end) as well as some mid-year dates to act as noise.
FISCAL_YEARS = list(range(2005, 2015))


def daterange(start: datetime, end: datetime, step_days: int = 180):
    """Generate dates from start to end every `step_days` days (inclusive)."""
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=step_days)


# ---------------------------------------------------------------------------
#   DB CREATION / POPULATION ROUTINES
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            ticker TEXT,
            sector TEXT
        );

        CREATE TABLE IF NOT EXISTS measurement_dates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_iso TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            date_id INTEGER NOT NULL,
            metric_type TEXT NOT NULL,
            value REAL NOT NULL,
            UNIQUE(company_id, date_id, metric_type),
            FOREIGN KEY(company_id) REFERENCES companies(id),
            FOREIGN KEY(date_id) REFERENCES measurement_dates(id)
        );
        """
    )
    conn.commit()


def ensure_company(conn: sqlite3.Connection, name: str, ticker: str = None, sector: str = None) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO companies(name, ticker, sector) VALUES (?,?,?)",
        (name, ticker, sector),
    )
    # fetch id (whether inserted now or pre-existing)
    cur = conn.execute("SELECT id FROM companies WHERE name = ?", (name,))
    return cur.fetchone()[0]


def ensure_date(conn: sqlite3.Connection, date_iso: str, description: str = None) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO measurement_dates(date_iso, description) VALUES (?,?)",
        (date_iso, description),
    )
    cur = conn.execute("SELECT id FROM measurement_dates WHERE date_iso = ?", (date_iso,))
    return cur.fetchone()[0]


def insert_return(conn: sqlite3.Connection, company_id: int, date_id: int, metric_type: str, value: float):
    conn.execute(
        "INSERT OR IGNORE INTO returns(company_id, date_id, metric_type, value) VALUES (?,?,?,?)",
        (company_id, date_id, metric_type, value),
    )


def populate_data(conn: sqlite3.Connection):
    # 1. Insert companies.
    apple_id = ensure_company(conn, "Apple Inc.", "AAPL", "Technology Hardware")

    other_ids = {
        name: ensure_company(conn, name, ticker, sector)
        for name, ticker, sector in OTHER_COMPANIES
    }

    # 2. Insert measurement dates (fiscal year ends plus noise dates every ~6 months).
    start_date = datetime(2005, 9, 30)
    end_date = datetime(2014, 9, 30)

    for d in daterange(start_date, end_date, step_days=180):
        iso = d.strftime("%Y-%m-%d")
        desc = f"Measurement on {iso}"
        ensure_date(conn, iso, desc)

    conn.commit()

    # 3. Insert Apple cumulative totals (ground truth).
    for date_iso, val in APPLE_CUMULATIVE_TOTAL.items():
        date_id = ensure_date(conn, date_iso)
        insert_return(conn, apple_id, date_id, "cumulative_total", val)

    # 4. Generate decoy "cumulative_total" values for other companies on *all* fiscal dates.
    fiscal_iso_dates = [f"{year}-09-30" for year in FISCAL_YEARS]

    for company_name, company_id in other_ids.items():
        base = random.uniform(80, 120)
        growth = random.uniform(-5, 20)  # yearly growth percentage for decoys
        current = base
        for iso in fiscal_iso_dates:
            date_id = ensure_date(conn, iso)
            insert_return(conn, company_id, date_id, "cumulative_total", round(current, 2))
            # update current for next loop
            current += current * (growth / 100.0)

    # 5. Insert **additional metrics** (dividend_yield) to add noise.
    for company_id in [apple_id] + list(other_ids.values()):
        for iso in fiscal_iso_dates:
            date_id = ensure_date(conn, iso)
            dividend_yield = round(random.uniform(0, 5), 2)
            insert_return(conn, company_id, date_id, "dividend_yield", dividend_yield)

    conn.commit()


# ---------------------------------------------------------------------------
#   MAIN ENTRY POINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored (default: synthetic_finance.db)",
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
