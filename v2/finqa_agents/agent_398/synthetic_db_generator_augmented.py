import argparse
import random
import sqlite3
from pathlib import Path
from typing import List

"""
Augmented synthetic finance database generator (fixed version).

Changes / fixes vs. previous faulty version:
1.  When an old database already exists with an incompatible schema (from the
    *basic* generator), attempting to create new tables that share names but
    different columns will fail.  We therefore **drop** any potentially
    conflicting tables before recreating the schema.
2.  `fetch_id()` previously guessed the primary-key column name via a brittle
    string slice.  It is now replaced with a deterministic mapping from table
    names to their PK column names.
"""

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

COMPANY_OF_INTEREST = "Entergy New Orleans, Inc."
DEFAULT_DB_PATH = "synthetic_finance.db"  # keep identical so downstream code continues to work

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def execute_script(conn: sqlite3.Connection, script: str) -> None:
    """Run a multi-statement SQL script with foreign-keys enabled."""
    cur = conn.cursor()
    cur.executescript("PRAGMA foreign_keys = ON;\n" + script)
    conn.commit()


# ---------------------------------------------------------------------------
#   1.  DDL – schema definition  (with upfront *DROP*s to avoid conflicts)
# ---------------------------------------------------------------------------

DROP_SQL = """
PRAGMA foreign_keys = OFF;
DROP TABLE IF EXISTS quarterly_stub;
DROP TABLE IF EXISTS fact_financials;
DROP TABLE IF EXISTS dim_metrics;
DROP TABLE IF EXISTS dim_years;
DROP TABLE IF EXISTS companies;
PRAGMA foreign_keys = ON;
"""

SCHEMA_SQL = """
-- Companies master table
CREATE TABLE IF NOT EXISTS companies (
    company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    legal_name   TEXT UNIQUE NOT NULL,
    ticker       TEXT
);

-- Dimension: calendar years
CREATE TABLE IF NOT EXISTS dim_years (
    year_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    yr       INTEGER UNIQUE NOT NULL
);

-- Dimension: metric names
CREATE TABLE IF NOT EXISTS dim_metrics (
    metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_name  TEXT UNIQUE NOT NULL
);

-- Fact table (amounts stored in *thousands* USD)
CREATE TABLE IF NOT EXISTS fact_financials (
    fact_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id       INTEGER NOT NULL,
    year_id          INTEGER NOT NULL,
    metric_id        INTEGER NOT NULL,
    amount_thousand  REAL NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(company_id),
    FOREIGN KEY(year_id)    REFERENCES dim_years(year_id),
    FOREIGN KEY(metric_id)  REFERENCES dim_metrics(metric_id)
);

-- Pure noise  – quarterly stub
CREATE TABLE IF NOT EXISTS quarterly_stub (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id   INTEGER,
    fiscal_qtr   TEXT,
    fake_number  REAL
);
"""

# ---------------------------------------------------------------------------
#   2.  Seed helper utilities
# ---------------------------------------------------------------------------

def seed_dim_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Years 2010-2020 inclusive
    cur.executemany(
        "INSERT OR IGNORE INTO dim_years (yr) VALUES (?)",
        [(y,) for y in range(2010, 2021)],
    )

    metric_names = [
        "net revenue",
        "operating income",
        "total assets",
        "ebitda",
        "gross profit",
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO dim_metrics (metric_name) VALUES (?)",
        [(m,) for m in metric_names],
    )
    conn.commit()


def seed_companies(conn: sqlite3.Connection) -> int:
    """Insert the target company plus distractors; return *target* company_id."""
    cur = conn.cursor()

    companies: List[tuple] = [
        (COMPANY_OF_INTEREST, "ENOI"),
        ("Acme Renewable Holdings, Ltd.", "ARH"),
        ("Bayou Delta Power Corp.", "BDPC"),
        ("Gulf Transmission Partners LLC", "GTP"),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO companies (legal_name, ticker) VALUES (?,?)",
        companies,
    )

    company_id = cur.execute(
        "SELECT company_id FROM companies WHERE legal_name = ?",
        (COMPANY_OF_INTEREST,),
    ).fetchone()[0]
    conn.commit()
    return company_id


# Mapping from table name ➜ primary-key column name
PK_COL = {
    "dim_years": "year_id",
    "dim_metrics": "metric_id",
}

def fetch_id(conn: sqlite3.Connection, table: str, lookup_col: str, value) -> int:
    """Return the primary-key ID from *table* where *lookup_col* == value."""
    pk_col = PK_COL[table]
    cur = conn.cursor()
    row = cur.execute(
        f"SELECT {pk_col} FROM {table} WHERE {lookup_col} = ?",
        (value,),
    ).fetchone()
    if row is None:
        raise KeyError(f"Value '{value}' not found in {table}.{lookup_col}")
    return row[0]


def insert_financial_fact(
    conn: sqlite3.Connection,
    company_id: int,
    year: int,
    metric: str,
    amount_millions: float,
) -> None:
    """Insert a single fact row converting millions ➜ thousands."""
    year_id = fetch_id(conn, "dim_years", "yr", year)
    metric_id = fetch_id(conn, "dim_metrics", "metric_name", metric)
    amount_thousand = amount_millions * 1_000  # scale
    conn.execute(
        """
        INSERT INTO fact_financials (company_id, year_id, metric_id, amount_thousand)
        VALUES (?,?,?,?)
        """,
        (company_id, year_id, metric_id, amount_thousand),
    )


def seed_financials(conn: sqlite3.Connection, target_company_id: int) -> None:
    cur = conn.cursor()

    # ------- essential rows (needed for the correct answer) ---------
    essentials = [
        (2015, "net revenue", 293.9),
        (2016, "net revenue", 317.2),
    ]
    for yr, metric, amt in essentials:
        insert_financial_fact(conn, target_company_id, yr, metric, amt)

    # ------- distractor rows for the target company ---------------
    distractor_metrics = ["operating income", "total assets", "gross profit"]
    for yr in range(2013, 2020):
        for metric in distractor_metrics:
            insert_financial_fact(
                conn,
                target_company_id,
                yr,
                metric,
                round(random.uniform(50, 500), 1),
            )

    # ------- random noise for *other* companies --------------------
    other_ids = [row[0] for row in cur.execute(
        "SELECT company_id FROM companies WHERE company_id != ?",
        (target_company_id,),
    )]

    for cid in other_ids:
        for yr in range(2010, 2021):
            for metric in ["net revenue", "operating income", "total assets"]:
                insert_financial_fact(
                    conn,
                    cid,
                    yr,
                    metric,
                    round(random.uniform(100, 800), 1),
                )

    conn.commit()


def seed_quarterly_noise(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    fiscal_qtrs = ["Q1", "Q2", "Q3", "Q4"]
    company_ids = [row[0] for row in cur.execute("SELECT company_id FROM companies")]

    for cid in company_ids:
        for yr in range(2018, 2021):
            for q in fiscal_qtrs:
                cur.execute(
                    "INSERT INTO quarterly_stub (company_id, fiscal_qtr, fake_number) VALUES (?,?,?)",
                    (cid, f"{yr}-{q}", round(random.uniform(-200, 200), 2)),
                )
    conn.commit()


# ---------------------------------------------------------------------------
#   3.  Orchestration (create + seed)
# ---------------------------------------------------------------------------

def create_and_seed_db(db_path: str = DEFAULT_DB_PATH) -> None:
    db_path = str(db_path)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        # 1️⃣  Start with a clean slate to avoid schema mismatch issues
        execute_script(conn, DROP_SQL + SCHEMA_SQL)

        # 2️⃣  Populate dim tables and companies
        seed_dim_tables(conn)
        target_company_id = seed_companies(conn)

        # 3️⃣  Financial facts & assorted noise
        seed_financials(conn, target_company_id)
        seed_quarterly_noise(conn)


# ---------------------------------------------------------------------------
#   4.  CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance SQLite DB (fixed version).")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB should be written")
    args = parser.parse_args()

    create_and_seed_db(args.output)
