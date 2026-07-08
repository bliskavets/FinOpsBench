import argparse
import sqlite3
from pathlib import Path
from random import uniform, choice, randint

# ------------------------
# Helpers for data creation
# ------------------------
SECTORS = [
    "Consumer Discretionary",
    "Technology",
    "Industrials",
    "Health Care",
    "Financials",
    "Energy",
    "Utilities",
    "Real Estate",
]

DUMMY_COMPANIES = [
    ("Acme Robotics Inc.", "ACRB", "Technology"),
    ("Global Energy Corp.", "GLEN", "Energy"),
    ("Sunshine Real Estate Trust", "SRET", "Real Estate"),
    ("BlueWave Utilities LLC", "BWUT", "Utilities"),
    ("MediCore Health Systems", "MCHS", "Health Care"),
    ("FlyHigh Airlines", "FHAA", "Industrials"),
]

RCL_ROW_VALUES = {
    "12/13": 100.00,
    "12/14": 176.94,
    "12/15": 220.72,
    "12/16": 182.99,
    "12/17": 271.25,
    "12/18": 227.46,
}

YEARS_LABELS = ["12/13", "12/14", "12/15", "12/16", "12/17", "12/18"]

# ------------------------
# Database initialisation
# ------------------------

def create_connection(db_file: str):
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            ticker       TEXT UNIQUE,
            sector       TEXT
        );

        CREATE TABLE metrics (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            metric_type  TEXT NOT NULL,   -- e.g. 'indexed_total_return', 'price', 'revenue'
            report_date  TEXT NOT NULL,   -- ISO YYYY-MM-DD
            label        TEXT NOT NULL,   -- Disclosure label (e.g., '12/14')
            value        REAL NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id) ON DELETE CASCADE
        );

        CREATE INDEX idx_metrics_company_type_label ON metrics(company_id, metric_type, label);
        """
    )
    conn.commit()


# ------------------------
# Populate data
# ------------------------


def insert_company(cur: sqlite3.Cursor, name: str, ticker: str, sector: str) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO companies (name, ticker, sector) VALUES (?, ?, ?);",
        (name.lower(), ticker, sector),
    )
    cur.execute("SELECT company_id FROM companies WHERE name = ?;", (name.lower(),))
    return cur.fetchone()[0]


def random_date_for_label(label: str) -> str:
    # Map '12/14' -> '2014-12-31' etc.
    year = 2000 + int(label.split("/")[1])
    return f"{year}-12-31"


def populate_rcl(cur: sqlite3.Cursor):
    rcl_id = insert_company(cur, "royal caribbean cruises ltd .", "RCL", "Consumer Discretionary")
    for lbl, val in RCL_ROW_VALUES.items():
        report_date = random_date_for_label(lbl)
        cur.execute(
            """INSERT INTO metrics (company_id, metric_type, report_date, label, value)
                   VALUES (?, 'indexed_total_return', ?, ?, ?);""",
            (rcl_id, report_date, lbl, val),
        )


def populate_dummy_companies(cur: sqlite3.Cursor):
    for name, ticker, sector in DUMMY_COMPANIES:
        cid = insert_company(cur, name, ticker, sector)
        # create noisy metrics for same labels but random values
        for lbl in YEARS_LABELS:
            report_date = random_date_for_label(lbl)
            # create unrelated metric types
            cur.execute(
                "INSERT INTO metrics (company_id, metric_type, report_date, label, value) VALUES (?, 'price', ?, ?, ?);",
                (cid, report_date, lbl, round(uniform(20, 500), 2)),
            )
            # maybe also include indexed_total_return to act as distractors
            cur.execute(
                "INSERT INTO metrics (company_id, metric_type, report_date, label, value) VALUES (?, 'indexed_total_return', ?, ?, ?);",
                (cid, report_date, lbl, round(uniform(50, 300), 2)),
            )

        # Insert some revenues (irrelevant)
        for year in range(2013, 2019):
            cur.execute(
                "INSERT INTO metrics (company_id, metric_type, report_date, label, value) VALUES (?, 'revenue', ?, ?, ?);",
                (
                    cid,
                    f"{year}-12-31",
                    str(year),
                    round(uniform(1_000_000, 10_000_000), 0),
                ),
            )


def populate_indices(cur: sqlite3.Cursor):
    indices = [
        ("s&p 500", "SPXP", "Index"),
        ("dow jones u.s . travel & leisure", "DJUSTL", "Index"),
    ]
    index_values = {
        "s&p 500": {
            "12/13": 100.00,
            "12/14": 113.69,
            "12/15": 115.26,
            "12/16": 129.05,
            "12/17": 157.22,
            "12/18": 150.33,
        },
        "dow jones u.s . travel & leisure": {
            "12/13": 100.00,
            "12/14": 116.37,
            "12/15": 123.23,
            "12/16": 132.56,
            "12/17": 164.13,
            "12/18": 154.95,
        },
    }
    for name, ticker, sector in indices:
        cid = insert_company(cur, name, ticker, sector)
        for lbl, val in index_values[name].items():
            report_date = random_date_for_label(lbl)
            cur.execute(
                "INSERT INTO metrics (company_id, metric_type, report_date, label, value) VALUES (?, 'indexed_total_return', ?, ?, ?);",
                (cid, report_date, lbl, val),
            )


# ------------------------
# Main entry
# ------------------------

def main(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = create_connection(db_path)
    try:
        init_db(conn)
        cur = conn.cursor()
        populate_rcl(cur)
        populate_dummy_companies(cur)
        populate_indices(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file path to generate.",
    )
    args = parser.parse_args()
    main(args.output)
