"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~
High-level, human-readable helper functions ("tools") that sit on top of
``synthetic_finance.db`` – the augmented SQLite database produced by
``synthetic_db_generator_augmented.py``.

The guiding design principle is **granularity**: instead of a single helper
that gives the final value, we expose several small abstractions so that
solving the task requires multiple hops (identifying a company, locating the
proper reconciliation header, then digging into the line items, …).

Each public function is intended to be whitelisted for an agentic LM to call.
No direct SQL execution capability is exposed.
"""
from __future__ import annotations

import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH: str = "synthetic_finance.db"  # default path where the DB is generated

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:  # pragma: no cover
    """Obtain a SQLite connection with *foreign keys* enforced."""
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetch_one(sql: str, params: tuple, db_path: Optional[str] = None):
    """Utility to run a SELECT and fetch a single row (first column)."""
    conn = _connect(db_path)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s with params %s" % (sql, params))
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_company_names(db_path: Optional[str] = None) -> List[str]:
    """Return all company names present in the database (alphabetical order)."""
    conn = _connect(db_path)
    try:
        cur = conn.execute("SELECT name FROM company ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_company_id_by_name(name: str, db_path: Optional[str] = None) -> int:
    """Resolve the *company* primary-key for a given company *name*."""
    sql = "SELECT id FROM company WHERE name = ?;"
    return int(_fetch_one(sql, (name,), db_path))


def list_fiscal_years(db_path: Optional[str] = None) -> List[int]:
    """Return all fiscal years available in the DB (ascending)."""
    conn = _connect(db_path)
    try:
        cur = conn.execute("SELECT year FROM fiscal_year ORDER BY year ASC;")
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_fiscal_year_id(year: int, db_path: Optional[str] = None) -> int:
    """Return the *fiscal_year* table ID for the supplied calendar *year*."""
    sql = "SELECT id FROM fiscal_year WHERE year = ?;"
    return int(_fetch_one(sql, (year,), db_path))


def list_tax_reconciliation_categories(
    company_id: int, fiscal_year_id: int, db_path: Optional[str] = None
) -> List[str]:
    """List all reconciliation *categories* attached to a (company, year) pair.

    Examples of categories are "unrecognized_tax_benefits" or
    "deferred_tax_assets".
    """
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            """
            SELECT DISTINCT category
            FROM tax_reconciliation_header
            WHERE company_id     = ?
              AND fiscal_year_id = ?
            ORDER BY category;
            """,
            (company_id, fiscal_year_id),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_tax_reconciliation_header_id(
    company_id: int,
    fiscal_year_id: int,
    category: str,
    db_path: Optional[str] = None,
) -> int:
    """Return the primary-key of the reconciliation *header* matching all keys."""
    sql = (
        "SELECT id FROM tax_reconciliation_header "
        "WHERE company_id = ? AND fiscal_year_id = ? AND category = ?;"
    )
    return int(_fetch_one(sql, (company_id, fiscal_year_id, category), db_path))


def list_reconciliation_line_labels(header_id: int, db_path: Optional[str] = None) -> List[str]:
    """Return every *label* (line item description) underneath a header."""
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            "SELECT label FROM tax_reconciliation_line WHERE header_id = ? ORDER BY id;",
            (header_id,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_line_amount(
    header_id: int,
    label_keyword: str,
    db_path: Optional[str] = None,
) -> float:
    """Fetch the *amount* of a specific line item, identified by *label_keyword*.

    Only the first line whose label starts with the supplied keyword
    (case-insensitive) is returned, mirroring the behaviour from the simpler
    environment.
    """
    sql = (
        "SELECT amount FROM tax_reconciliation_line "
        "WHERE header_id = ? AND LOWER(label) LIKE LOWER(?) || '%' LIMIT 1;"
    )
    return float(_fetch_one(sql, (header_id, label_keyword), db_path))


# ----------  Supplementary / Distractor tools  ----------------------------

def get_currency_rate(currency_code: str, year: int, db_path: Optional[str] = None) -> float:
    """Return the FX *rate_to_usd* for *currency_code* in the requested *year*.

    The tool is *not* needed to solve the task but may appear attractive to an
    unaware agent (a deliberate distraction).
    """
    sql = (
        "SELECT rate_to_usd FROM currency_rate WHERE currency = ? AND fiscal_year = ?;"
    )
    return float(_fetch_one(sql, (currency_code.upper(), year), db_path))


# ----------  Pure-Python helper (no DB access)  ---------------------------

def calculate_percentage_change(start_value: float, end_value: float) -> float:
    """Generic percentage change utility.

    Formula used::

        ((end_value - start_value) / start_value) * 100
    """
    if start_value == 0:
        raise ZeroDivisionError("Start value is zero – cannot compute % change.")
    return ((end_value - start_value) / start_value) * 100
