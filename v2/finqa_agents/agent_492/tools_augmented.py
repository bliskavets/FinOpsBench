import os
import sqlite3
from typing import List, Sequence, Union

"""
A richer set of high-level helpers that sit on top of the augmented schema
created by ``synthetic_db_generator_augmented.py``.  The guiding principle is
that *no function gives the final answer outright* – the user (or an agent)
will have to compose several of them in order to obtain the desired
percentage.

All helpers hide the SQL details and expose a clean Pythonic interface that
returns native objects (ints, floats, lists).  The database file is expected
at the path specified by the environment variable ``SYNTHETIC_FINANCE_DB``; if
that variable is absent we fall back to the default file name produced by the
DB-generation script.
"""

_DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal utility helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _db_path() -> str:
    return os.getenv("SYNTHETIC_FINANCE_DB", _DEFAULT_DB_PATH)


def _execute_fetchall(sql: str, params: Sequence[Union[int, str, float]]):
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _execute_fetchone(sql: str, params: Sequence[Union[int, str, float]]):
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s" % sql)
    return row

# ---------------------------------------------------------------------------
# TOOL 1 – map human company name → internal company_id
# ---------------------------------------------------------------------------

def resolve_company_id(company_name: str) -> int:
    """Return the internal numeric *company_id* for the given company name."""
    sql = "SELECT id FROM companies WHERE name = ?;"
    row = _execute_fetchone(sql, (company_name,))
    return int(row[0])

# ---------------------------------------------------------------------------
# TOOL 2 – obtain amount **declared** for a (company, year)
# ---------------------------------------------------------------------------

def get_declared_amount(company_id: int, year: int) -> float:
    """Return the dividend amount *declared* for a specific company & year."""
    sql = (
        "SELECT amount_declared FROM dividend_declarations "
        "WHERE company_id = ? AND year = ?;"
    )
    row = _execute_fetchone(sql, (company_id, year))
    return float(row[0])

# ---------------------------------------------------------------------------
# TOOL 3 – list payment batch IDs for a (company, year)
# ---------------------------------------------------------------------------

def list_payment_batches(company_id: int, year: int) -> List[int]:
    """Return *all* payment-batch IDs belonging to a company for the given year."""
    sql = (
        "SELECT id FROM payment_batches WHERE company_id = ? AND year = ? "
        "ORDER BY id;"
    )
    rows = _execute_fetchall(sql, (company_id, year))
    return [int(r[0]) for r in rows]

# ---------------------------------------------------------------------------
# TOOL 4 – retrieve the individual tranche amounts for a batch
# ---------------------------------------------------------------------------

def get_batch_tranche_amounts(batch_id: int) -> List[float]:
    """Return a list with the amounts of every tranche inside *batch_id*."""
    sql = (
        "SELECT amount_paid FROM dividend_payments "
        "WHERE batch_id = ? ORDER BY tranche_no;"
    )
    rows = _execute_fetchall(sql, (batch_id,))
    return [float(r[0]) for r in rows]

# ---------------------------------------------------------------------------
# TOOL 5 – generic helper: sum up numbers in a list
# ---------------------------------------------------------------------------

def sum_numbers(values: List[float]) -> float:
    """Return the numerical sum of the supplied list of floats."""
    return float(sum(values))

# ---------------------------------------------------------------------------
# TOOL 6 – compute *ratio* given numerator & denominator
# ---------------------------------------------------------------------------

def calculate_ratio(numerator: float, denominator: float) -> float:
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero in ratio calculation.")
    return numerator / denominator

# ---------------------------------------------------------------------------
# TOOL 7 – convert ratio to 0–100 percentage
# ---------------------------------------------------------------------------

def ratio_to_percentage(ratio: float) -> float:
    return ratio * 100.0

# ---------------------------------------------------------------------------
# TOOL 8 – nice human formatting (“98.2%”)
# ---------------------------------------------------------------------------

def format_percentage(value: float) -> str:
    return f"{value:.1f}%"

# ---------------------------------------------------------------------------
# (Optional / noisy) TOOL 9 – fetch latest equity issuance details
# ---------------------------------------------------------------------------

def get_latest_equity_issuance(company_id: int):
    """Return data about the most recent equity issuance (distractor)."""
    sql = (
        "SELECT issue_date, shares, price FROM equity_issuances "
        "WHERE company_id = ? ORDER BY issue_date DESC LIMIT 1;"
    )
    row = _execute_fetchone(sql, (company_id,))
    return {
        "issue_date": row[0],
        "shares": int(row[1]),
        "price": float(row[2]),
    }
