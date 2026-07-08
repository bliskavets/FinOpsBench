import argparse
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import random

# ---------------------------------------------------------------------------
# Synthetic Database Generator (augmented version – harder environment)
# ---------------------------------------------------------------------------
# This script creates a more complex SQLite schema than the minimal version.
# The cash, cash-equivalent and marketable-securities balances that are needed
# to answer the target question are now hidden inside a liquidity_breakdown
# table and have to be aggregated from multiple rows.  Additional unrelated
# tables/rows are produced to add noise and make tool design / path‐finding
# harder.
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core tables -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_year (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year_number   INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liquidity_breakdown (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL,
            category        TEXT    NOT NULL,                  -- e.g. cash, cash_equivalents …
            amount_musd     REAL    NOT NULL,                  -- stored in millions of USD
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
        );
        """
    )

    # Noise tables ----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_raises (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            raise_date  TEXT    NOT NULL,
            source      TEXT    NOT NULL,
            amount_musd REAL    NOT NULL,
            comments    TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS key_ratios (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            ratio_name  TEXT    NOT NULL,
            value       REAL    NOT NULL
        );
        """
    )

    conn.commit()


def seed_fiscal_years(conn: sqlite3.Connection):
    """Ensure that fiscal years 2004–2008 exist."""
    cur = conn.cursor()
    years = [(y,) for y in range(2004, 2009)]
    cur.executemany("INSERT OR IGNORE INTO fiscal_year (year_number) VALUES (?);", years)
    conn.commit()


def get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.execute("SELECT id FROM fiscal_year WHERE year_number = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {year} missing in DB.")
    return int(row[0])


def seed_liquidity_breakdown(conn: sqlite3.Connection):
    """Insert component-level liquidity data for multiple years."""
    cur = conn.cursor()

    # Clean previous rows so the generator is idempotent.
    cur.execute("DELETE FROM liquidity_breakdown;")

    # Helper for bulk insert
    def add_components(year: int, cash: float, equivalents: float, marketable: float):
        fy_id = get_year_id(conn, year)
        rows = [
            (fy_id, "cash", cash),
            (fy_id, "cash_equivalents", equivalents),
            (fy_id, "marketable_securities", marketable),
        ]
        cur.executemany(
            "INSERT INTO liquidity_breakdown (fiscal_year_id, category, amount_musd) VALUES (?, ?, ?);",
            rows,
        )

    # True numbers required for the answer -------------------------------
    add_components(2005, cash=150.0, equivalents=200.0, marketable=57.5)   # total 407.5
    add_components(2006, cash=300.0, equivalents=350.0, marketable=111.8)  # total 761.8

    # Distractor years ----------------------------------------------------
    add_components(2004, cash=80.0, equivalents=120.0, marketable=20.0)
    add_components(2007, cash=400.0, equivalents=370.0, marketable=95.0)
    add_components(2008, cash=410.0, equivalents=380.0, marketable=90.0)

    conn.commit()


def seed_noise_tables(conn: sqlite3.Connection):
    """Populate the additional noise tables with random but plausible data."""
    cur = conn.cursor()

    # capital_raises
    cur.execute("DELETE FROM capital_raises;")
    start_date = datetime(2004, 1, 1)
    for _ in range(60):
        random_days = random.randint(0, 5 * 365)  # ~ five-year span
        date_str = (start_date + timedelta(days=random_days)).strftime("%Y-%m-%d")
        source = random.choice([
            "Public Equity Offering",
            "Private Placement",
            "Convertible Notes",
            "Strategic Partner Payment",
        ])
        amount = round(random.uniform(5.0, 600.0), 1)
        comments = "Synthetic noise data"
        cur.execute(
            "INSERT INTO capital_raises (raise_date, source, amount_musd, comments) VALUES (?, ?, ?, ?);",
            (date_str, source, amount, comments),
        )

    # key_ratios
    cur.execute("DELETE FROM key_ratios;")
    for year in range(2004, 2009):
        for ratio in ["current_ratio", "quick_ratio", "debt_to_equity", "gross_margin"]:
            value = round(random.uniform(0.5, 5.0), 2)
            cur.execute(
                "INSERT INTO key_ratios (year, ratio_name, value) VALUES (?, ?, ?);",
                (year, ratio, value),
            )

    conn.commit()


def main(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_fiscal_years(conn)
        seed_liquidity_breakdown(conn)
        seed_noise_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB with additional complexity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
