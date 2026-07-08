import argparse
import random
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List

# -----------------------------------------------------------------------------
# Synthetic data used to answer the *actual* question (Cadence only)
# -----------------------------------------------------------------------------
CADENCE_RETURNS: Dict[str, float] = {
    "1/3/2009": 100.00,
    "1/2/2010": 155.99,
    "1/1/2011": 215.10,
    "12/31/2011": 270.83,
    "12/29/2012": 350.00,
}

# Some additional benchmark indexes we keep from the basic environment
NASDAQ_RETURNS: Dict[str, float] = {
    "1/3/2009": 100.00,
    "1/2/2010": 139.32,
    "1/1/2011": 164.84,
    "12/31/2011": 167.06,
    "12/29/2012": 187.66,
}

SP400_IT_RETURNS: Dict[str, float] = {
    "1/3/2009": 100.00,
    "1/2/2010": 151.58,
    "1/1/2011": 198.02,
    "12/31/2011": 174.88,
    "12/29/2012": 201.26,
}

# -----------------------------------------------------------------------------
# Extra noisy entities & data meant to mislead naïve agents
# -----------------------------------------------------------------------------
NOISY_COMPANIES: List[str] = [
    "Alpha Micro Devices",
    "BetaSoft Technologies",
    "Gamma Hardware Solutions",
    "Delta Cloud Holdings",
    "Epsilon Semiconductor",
]

NOISY_INDEXES: List[str] = [
    "Dow Jones Industrial Average",
    "FTSE 100 Index",
    "Nikkei 225 Index",
]

# We will generate cumulative-return style numbers for the noisy entities.
# For realism we loosely base them on a random walk around 100.

def _generate_random_returns(dates: List[str]) -> Dict[str, float]:
    values: Dict[str, float] = {}
    current = 100.0
    for d in dates:
        # random walk step between -10% and +25%
        step = random.uniform(-0.10, 0.25)
        current = max(20.0, current * (1 + step))  # keep positive & non-trivial
        values[d] = round(current, 2)
    return values


# -----------------------------------------------------------------------------
# SQLite schema helpers
# -----------------------------------------------------------------------------
SCHEMA_SQL = {
    "companies": """
        CREATE TABLE IF NOT EXISTS companies (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL,
            entity_type    TEXT NOT NULL CHECK(entity_type IN ('company','index'))
        );
    """,
    "dates": """
        CREATE TABLE IF NOT EXISTS dates (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            date_text  TEXT UNIQUE NOT NULL,  -- original string e.g. 1/3/2009
            iso_date   TEXT NOT NULL,         -- ISO yyyy-mm-dd form for sanity
            year       INTEGER NOT NULL
        );
    """,
    "cumulative_returns": """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            date_id       INTEGER NOT NULL,
            cumulative_value REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id),
            FOREIGN KEY(date_id)    REFERENCES dates(id)
        );
    """,
}


# -----------------------------------------------------------------------------
# Core generation logic
# -----------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    for ddl in SCHEMA_SQL.values():
        cur.execute(ddl)
    conn.commit()


def _insert_dates(conn: sqlite3.Connection, all_dates: List[str]) -> None:
    """Insert every unique date string into the dates table."""
    cur = conn.cursor()
    for d in sorted(set(all_dates), key=lambda x: datetime.strptime(x, "%m/%d/%Y")):
        iso = datetime.strptime(d, "%m/%d/%Y").date().isoformat()
        year = datetime.strptime(d, "%m/%d/%Y").year
        cur.execute(
            "INSERT OR IGNORE INTO dates (date_text, iso_date, year) VALUES (?, ?, ?)",
            (d, iso, year),
        )
    conn.commit()


def _insert_company(conn: sqlite3.Connection, name: str, entity_type: str) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO companies (name, entity_type) VALUES (?, ?)",
        (name, entity_type),
    )
    conn.commit()
    company_id = cur.execute("SELECT id FROM companies WHERE name = ?", (name,)).fetchone()[0]
    return company_id


def _insert_returns(conn: sqlite3.Connection, company_id: int, returns: Dict[str, float]) -> None:
    cur = conn.cursor()
    for dt, val in returns.items():
        date_id = cur.execute("SELECT id FROM dates WHERE date_text = ?", (dt,)).fetchone()[0]
        cur.execute(
            "INSERT INTO cumulative_returns (company_id, date_id, cumulative_value) VALUES (?, ?, ?)",
            (company_id, date_id, val),
        )
    conn.commit()


def populate_database(conn: sqlite3.Connection) -> None:
    # Gather complete date universe
    base_dates = list(CADENCE_RETURNS.keys())
    noisy_extra_dates = [
        "3/15/2009",
        "6/1/2010",
        "9/21/2011",
        "4/30/2012",
        "11/15/2012",
    ]
    all_dates = base_dates + noisy_extra_dates

    _insert_dates(conn, all_dates)

    # Insert Cadence (the answer-relevant entity)
    cadence_id = _insert_company(conn, "Cadence Design Systems, Inc.", "company")
    _insert_returns(conn, cadence_id, CADENCE_RETURNS)

    # Insert benchmark indexes
    nasdaq_id = _insert_company(conn, "NASDAQ Composite Index", "index")
    _insert_returns(conn, nasdaq_id, NASDAQ_RETURNS)

    sp400_id = _insert_company(conn, "S&P 400 Information Technology", "index")
    _insert_returns(conn, sp400_id, SP400_IT_RETURNS)

    # Insert noisy companies with random data
    for comp in NOISY_COMPANIES:
        comp_id = _insert_company(conn, comp, "company")
        returns = _generate_random_returns(all_dates)
        _insert_returns(conn, comp_id, returns)

    # Insert noisy indexes with random data
    for idx in NOISY_INDEXES:
        idx_id = _insert_company(conn, idx, "index")
        returns = _generate_random_returns(all_dates)
        _insert_returns(conn, idx_id, returns)


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Always build a fresh DB

    conn = sqlite3.connect(db_path)
    try:
        _create_schema(conn)
        populate_database(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database generated at {db_path.resolve()}")


if __name__ == "__main__":  # pragma: no cover
    main()
