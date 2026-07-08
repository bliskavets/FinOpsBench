import argparse
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

"""synthetic_db_generator_augmented.py

Builds a more elaborate SQLite database that models Aon's financial data at a
segment level together with a variety of distracting but realistic looking
information (other companies, exchange rates, acquisition history, etc.).
The correct answer (113% revenue growth from 2010 → 2011) is still available
but now requires aggregating the three Aon business segments for each year.
"""
# ---------------------------------------------------------------------------
# CONSTANT / SYNTHETIC DATA
# ---------------------------------------------------------------------------

COMPANIES = [
    (1, "Aon"),  # target company
    (2, "Globex Corp"),  # competitor – irrelevant
    (3, "Initech")      # competitor – irrelevant
]

SEGMENTS = [
    # id, company_id, name
    (1, 1, "HR Solutions"),
    (2, 1, "Risk Solutions"),
    (3, 1, "Corporate / Other"),
    # competitor segments (noise)
    (4, 2, "Consulting"),
    (5, 2, "Insurance Brokerage"),
    (6, 3, "Tech Services"),
]

# Revenue figures (in millions USD) for Aon’s segments.  Values are chosen so
# that the summed revenue equals the numbers from the original markdown table
# (4501 for 2011, 2111 for 2010, 1267 for 2009).
SEGMENT_FINANCIALS = [
    # segment_id, year, revenue, operating_income, operating_margin
    # ---------------- 2009 ----------------
    (1, 2009, 500,  70, 14.0),
    (2, 2009, 700, 110, 15.7),
    (3, 2009,  67,  23, 34.3),
    # ---------------- 2010 ----------------
    (1, 2010, 820,  90, 11.0),
    (2, 2010,1200, 120, 10.0),
    (3, 2010,  91,  24, 26.4),
    # ---------------- 2011 ----------------
    (1, 2011,1800, 180, 10.0),
    (2, 2011,2500, 240,  9.6),
    (3, 2011, 201,  28, 13.9),

    # -------------------------------------------------------
    # Competitor data added purely to increase the search space
    # -------------------------------------------------------
    (4, 2009, 600,  60, 10.0),
    (5, 2009, 550,  90, 16.4),
    (6, 2009, 420,  55, 13.1),

    (4, 2010, 630,  70, 11.1),
    (5, 2010, 590,  95, 16.1),
    (6, 2010, 450,  60, 13.3),

    (4, 2011, 660,  78, 11.8),
    (5, 2011, 610, 100, 16.4),
    (6, 2011, 480,  66, 13.8),
]

# Simple FX table (noise)
CURRENCY_CODES = ["USD", "EUR", "GBP", "JPY"]

# ---------------------------------------------------------------------------
# SCHEMA CREATION HELPERS
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the full augmented schema."""
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id  INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS business_segments (
            segment_id  INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL REFERENCES companies(company_id),
            segment_name TEXT NOT NULL
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_financials (
            segment_id       INTEGER NOT NULL REFERENCES business_segments(segment_id),
            year             INTEGER NOT NULL,
            revenue          REAL    NOT NULL,   -- in millions USD
            operating_income REAL,
            operating_margin REAL,
            PRIMARY KEY (segment_id, year)
        );
        """
    )

    # Currency exchange rates (daily) – completely irrelevant to the answer
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            date          TEXT NOT NULL,
            currency_code TEXT NOT NULL,
            usd_rate      REAL NOT NULL,
            PRIMARY KEY (date, currency_code)
        );
        """
    )

    # Acquisition log – also irrelevant
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            acq_id      INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL REFERENCES companies(company_id),
            acquiree    TEXT NOT NULL,
            acq_date    TEXT NOT NULL,
            price_musd  REAL
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# POPULATION HELPERS
# ---------------------------------------------------------------------------

def populate_core_data(conn: sqlite3.Connection):
    """Insert companies, segments, and financial data for all years."""
    conn.executemany(
        "INSERT OR IGNORE INTO companies (company_id, name) VALUES (?, ?);",
        COMPANIES,
    )

    conn.executemany(
        "INSERT OR IGNORE INTO business_segments (segment_id, company_id, segment_name)\n         VALUES (?, ?, ?);",
        SEGMENTS,
    )

    conn.executemany(
        "INSERT OR REPLACE INTO segment_financials\n         (segment_id, year, revenue, operating_income, operating_margin)\n         VALUES (?, ?, ?, ?, ?);",
        SEGMENT_FINANCIALS,
    )

    conn.commit()


def populate_fx_rates(conn: sqlite3.Connection, start_date: str = "2009-01-01", end_date: str = "2011-12-31"):
    """Fill fx_rates with dummy data to create noise."""
    start = datetime.fromisoformat(start_date)
    end = datetime.fromisoformat(end_date)
    one_day = timedelta(days=1)

    rows = []
    curr_date = start
    while curr_date <= end:
        for code in CURRENCY_CODES:
            # Fake but deterministic rate derived from date and currency code length
            rate = round((hash(code + curr_date.isoformat()) % 10000) / 10000 + 0.5, 4)
            rows.append((curr_date.isoformat(), code, rate))
        curr_date += one_day

    conn.executemany(
        "INSERT OR REPLACE INTO fx_rates (date, currency_code, usd_rate) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def populate_acquisitions(conn: sqlite3.Connection):
    """Insert a couple of fake acquisition records for yet more distraction."""
    acquisitions_data = [
        (1, 1, "Hewitt Associates", "2010-10-01", 4900),
        (2, 2, "SmallCo Ltd", "2011-05-15", 250),
        (3, 3, "ImaginarySoft", "2009-07-22", 120),
    ]

    conn.executemany(
        "INSERT OR REPLACE INTO acquisitions (acq_id, company_id, acquiree, acq_date, price_musd)\n         VALUES (?, ?, ?, ?, ?);",
        acquisitions_data,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------

def generate_database(db_path: Path):
    """Orchestrate schema creation and data population."""
    if db_path.exists():
        db_path.unlink()  # fresh start to avoid mixed schemas
    with sqlite3.connect(str(db_path)) as conn:
        create_schema(conn)
        populate_core_data(conn)
        populate_fx_rates(conn)
        populate_acquisitions(conn)


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database for the Aon financial scenario",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file to create/overwrite.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_database(db_path)
    print(f"Augmented synthetic database generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()