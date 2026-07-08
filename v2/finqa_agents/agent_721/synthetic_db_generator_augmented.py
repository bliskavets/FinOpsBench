import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ------------------------- Helper data ------------------------------------

APPLIED_MATERIALS_RETURNS = {
    "2012-10-28": 100.00,
    "2013-10-27": 171.03,
    "2014-10-26": 207.01,
    "2015-10-25": 165.34,
    "2016-10-30": 293.64,
    "2017-10-29": 586.91,
}

OTHER_DATES = [
    "2012-10-28",
    "2013-10-27",
    "2014-10-26",
    "2015-10-25",
    "2016-10-30",
    "2017-10-29",
]

# ----------------------------------------------------------------------------
#                               SCHEMA
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Basic company dimension table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            ticker  TEXT UNIQUE,
            sector  TEXT
        );
        """
    )

    # One row per (company, specific report date)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            report_date  TEXT NOT NULL,   -- ISO date string YYYY-MM-DD
            FOREIGN KEY(company_id) REFERENCES companies(id),
            UNIQUE(company_id, report_date)
        );
        """
    )

    # Multiple metrics can be attached to a single report (creates noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            report_id    INTEGER NOT NULL,
            metric_type  TEXT NOT NULL,   -- e.g. cumulative_total_return, net_income, etc.
            value        REAL NOT NULL,
            PRIMARY KEY(report_id, metric_type),
            FOREIGN KEY(report_id) REFERENCES reports(id)
        );
        """
    )

    # Dividend declarations (completely irrelevant for the current task)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends (
            company_id     INTEGER NOT NULL,
            ex_date        TEXT NOT NULL,
            dividend_per_share REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    conn.commit()

# ----------------------------------------------------------------------------
#                       DATA GENERATION HELPERS
# ----------------------------------------------------------------------------

def insert_company(conn: sqlite3.Connection, name: str, ticker: str, sector: str) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO companies (name, ticker, sector) VALUES (?, ?, ?)",
        (name, ticker, sector),
    )
    conn.commit()
    return cur.execute("SELECT id FROM companies WHERE name = ?", (name,)).fetchone()[0]


def insert_report(conn: sqlite3.Connection, company_id: int, report_date: str) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO reports (company_id, report_date) VALUES (?, ?)",
        (company_id, report_date),
    )
    conn.commit()
    return cur.execute(
        "SELECT id FROM reports WHERE company_id = ? AND report_date = ?",
        (company_id, report_date),
    ).fetchone()[0]


def insert_metric(
    conn: sqlite3.Connection, report_id: int, metric_type: str, value: float
) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO metrics (report_id, metric_type, value) VALUES (?, ?, ?)",
        (report_id, metric_type, value),
    )
    conn.commit()


def seed_applied_materials(conn: sqlite3.Connection) -> None:
    company_id = insert_company(conn, "Applied Materials", "AMAT", "Semiconductors")
    for date_str, val in APPLIED_MATERIALS_RETURNS.items():
        report_id = insert_report(conn, company_id, date_str)
        insert_metric(conn, report_id, "cumulative_total_return", val)
        # Add a red-herring metric to increase noise
        insert_metric(conn, report_id, "net_income", random.uniform(1_000, 5_000))


def generate_random_returns() -> List[Tuple[str, float]]:
    base = random.uniform(80, 120)
    data = []
    for date in OTHER_DATES:
        # incrementally change by -20% to +40%
        change = random.uniform(-0.2, 0.4)
        base = base * (1 + change)
        data.append((date, round(base, 2)))
    return data


def seed_other_companies(conn: sqlite3.Connection) -> None:
    others = [
        ("NVIDIA", "NVDA", "Semiconductors"),
        ("Intel", "INTC", "Semiconductors"),
        ("Tesla", "TSLA", "Automotive"),
    ]
    for name, ticker, sector in others:
        cid = insert_company(conn, name, ticker, sector)
        for date_str, val in generate_random_returns():
            rid = insert_report(conn, cid, date_str)
            insert_metric(conn, rid, "cumulative_total_return", val)
            insert_metric(conn, rid, "operating_margin", random.uniform(5, 50))


def seed_dividends(conn: sqlite3.Connection) -> None:
    # Simple quarterly dividends for Applied Materials (noise only)
    cid = conn.execute(
        "SELECT id FROM companies WHERE name = ?", ("Applied Materials",)
    ).fetchone()[0]
    years = [2015, 2016, 2017]
    for y in years:
        for m in (1, 4, 7, 10):
            ex_date = f"{y}-{m:02d}-15"
            conn.execute(
                "INSERT INTO dividends (company_id, ex_date, dividend_per_share) VALUES (?, ?, ?)",
                (cid, ex_date, 0.1),
            )
    conn.commit()

# ----------------------------------------------------------------------------
#                               MAIN ENTRY
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file to create / overwrite",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # overwrite for repeatability

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_applied_materials(conn)
        seed_other_companies(conn)
        seed_dividends(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
