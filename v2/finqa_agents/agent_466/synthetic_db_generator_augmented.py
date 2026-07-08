import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""Augmented synthetic finance DB generator (fixed version).

This script builds a SQLite database that stores multi-company, multi-year
income–statement information.  It intentionally contains extra tables and lots
of irrelevant data to make reasoning harder for an autonomous agent, while
still preserving a clean path to the information required to answer the target
question (Goldman Sachs total-net-revenue growth 2016 ➜ 2017).
"""

DB_FILENAME_DEFAULT = "synthetic_finance.db"

# Ground-truth figures (USD millions) for Goldman Sachs.
_GS_TRUE_DATA: List[Tuple[int, float]] = [
    (2016, 30_790.0),
    (2017, 32_730.0),
    (2018, 36_616.0),
]

# Line-items we will generate.  Only "total net revenues" is required for the
# downstream task; the others create noise.
LINE_ITEMS: List[str] = [
    "investment banking",
    "investment management",
    "commissions and fees",
    "market making",
    "other principal transactions",
    "interest income",
    "interest expense",
    "net interest income",
    "total net revenues",  # <— matters for the answer
    # Decoy / filler items
    "operating expenses",
    "provision for credit losses",
    "pretax earnings",
    "net earnings",
]

# A couple of additional companies purely for distraction.
COMPANIES = [
    ("GS", "The Goldman Sachs Group, Inc."),
    ("JPM", "JPMorgan Chase & Co."),
    ("MS", "Morgan Stanley"),
]

###############################################################################
# Internal helpers
###############################################################################

def _remove_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented schema."""
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker       TEXT UNIQUE NOT NULL,
            name         TEXT NOT NULL
        );

        CREATE TABLE fiscal_years (
            year_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            UNIQUE(company_id, fiscal_year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE line_items (
            item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financials (
            financial_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id         INTEGER NOT NULL,
            item_id         INTEGER NOT NULL,
            amount_millions REAL    NOT NULL,
            UNIQUE(year_id, item_id),
            FOREIGN KEY (year_id) REFERENCES fiscal_years(year_id),
            FOREIGN KEY (item_id) REFERENCES line_items(item_id)
        );
        """
    )


def _populate_static_reference_data(cur: sqlite3.Cursor):
    """Insert reference rows for companies & line-items."""
    cur.executemany("INSERT INTO companies(ticker, name) VALUES(?, ?);", COMPANIES)
    cur.executemany("INSERT INTO line_items(name) VALUES(?);", [(n,) for n in LINE_ITEMS])


# ---------------------------------------------------------------------------
# ID-lookup helpers (robust to plural table names)
# ---------------------------------------------------------------------------

def _get_id(cur: sqlite3.Cursor, table: str, where_col: str, value):
    """Return the primary-key ID from *table* where *where_col* equals *value*."""
    # Explicit mapping avoids the previous buggy heuristic.
    id_column_map = {
        "companies": "company_id",
        "line_items": "item_id",
        "fiscal_years": "year_id",
    }
    id_col = id_column_map[table]
    cur.execute(f"SELECT {id_col} FROM {table} WHERE {where_col} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"{value!r} not found in table {table}")
    return row[0]


def _get_year_id(cur: sqlite3.Cursor, company_id: int, fiscal_year: int) -> int:
    cur.execute(
        """SELECT year_id FROM fiscal_years
           WHERE company_id = ? AND fiscal_year = ?;""",
        (company_id, fiscal_year),
    )
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Year {fiscal_year} for company_id={company_id} not found.")
    return row[0]


# ---------------------------------------------------------------------------
# Data-insertion routines
# ---------------------------------------------------------------------------

def _insert_gs_data(cur: sqlite3.Cursor):
    """Insert the ground-truth Goldman Sachs figures plus noisy extras."""
    gs_id = _get_id(cur, "companies", "ticker", "GS")
    line_item_ids = {n: _get_id(cur, "line_items", "name", n) for n in LINE_ITEMS}

    # Ensure fiscal-year rows exist & then insert financials.
    random.seed(42)
    for year, total_net_rev in _GS_TRUE_DATA:
        cur.execute(
            "INSERT OR IGNORE INTO fiscal_years(company_id, fiscal_year) VALUES(?, ?);",
            (gs_id, year),
        )
        year_id = _get_year_id(cur, gs_id, year)

        for item in LINE_ITEMS:
            if item == "total net revenues":
                amount = total_net_rev
            elif item == "interest income":
                amount = round(total_net_rev * random.uniform(0.3, 0.6), 2)
            elif item == "interest expense":
                amount = round(total_net_rev * random.uniform(0.2, 0.5), 2)
            else:
                amount = round(total_net_rev * random.uniform(0.02, 0.15), 2)
            cur.execute(
                "INSERT INTO financials(year_id, item_id, amount_millions) VALUES (?,?,?);",
                (year_id, line_item_ids[item], amount),
            )


def _insert_noise_for_other_companies(cur: sqlite3.Cursor):
    """Populate random data for JPM & MS to increase DB complexity."""
    random.seed(99)
    line_item_ids = {n: _get_id(cur, "line_items", "name", n) for n in LINE_ITEMS}

    for ticker in ("JPM", "MS"):
        c_id = _get_id(cur, "companies", "ticker", ticker)
        for yr in range(2014, 2020):
            cur.execute(
                "INSERT OR IGNORE INTO fiscal_years(company_id, fiscal_year) VALUES(?, ?);",
                (c_id, yr),
            )
            year_id = _get_year_id(cur, c_id, yr)
            base_val = random.uniform(20_000, 45_000)
            for item in LINE_ITEMS:
                amount = (
                    round(base_val, 2)
                    if item == "total net revenues"
                    else round(base_val * random.uniform(0.05, 0.4), 2)
                )
                cur.execute(
                    "INSERT OR IGNORE INTO financials(year_id, item_id, amount_millions) VALUES (?,?,?);",
                    (year_id, line_item_ids[item], amount),
                )


###############################################################################
# Public build function & CLI
###############################################################################

def build_augmented_database(db_path: str):
    """Create the SQLite DB end-to-end."""
    _remove_if_exists(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_static_reference_data(cur)
    _insert_gs_data(cur)
    _insert_noise_for_other_companies(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed)")
    parser.add_argument("--output", default=DB_FILENAME_DEFAULT, help="SQLite DB file name")
    args = parser.parse_args()

    build_augmented_database(args.output)
    print(f"Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()
