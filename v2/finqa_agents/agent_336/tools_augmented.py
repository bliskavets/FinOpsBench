import sqlite3
from pathlib import Path
from typing import List

"""
A richer collection of helper *tools* that work on the **augmented** synthetic
finance database built by ``synthetic_db_generator_augmented.py``.

The guiding idea is to keep every tool *narrow in scope* so that answering the
question "What is the working-capital turnover in 2015?" requires a genuine
multi-step chain of calls.  A few deliberately irrelevant tools are included to
increase the search space for an LLM agent.

All monetary amounts are expressed in **millions of U.S. dollars**, unless the
function docstring explicitly states otherwise.
"""

DB_PATH = Path("synthetic_finance.db").resolve()

# ---------------------------------------------------------------------------
#   Internal helpers
# ---------------------------------------------------------------------------


def _get_connection():
    """Return a *read-only* SQLite connection to the finance DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# Generic, low-level fetch that other helpers build upon.

def _get_balance_sheet_value(company_id: int, year: int, account: str) -> int:
    query = (
        "SELECT value FROM balance_sheet_accounts "
        "WHERE company_id = ? AND year = ? AND account = ?"
    )
    with _get_connection() as con:
        row = con.execute(query, (company_id, year, account)).fetchone()
    if row is None or row[0] is None:
        raise ValueError(
            f"Account '{account}' for company_id={company_id}, year={year} not found."
        )
    return int(row[0])


# ---------------------------------------------------------------------------
#   Company-level lookup tools
# ---------------------------------------------------------------------------


def list_company_names() -> List[str]:
    """Return alphabetically-sorted names of all companies in the database."""
    with _get_connection() as con:
        rows = con.execute("SELECT name FROM companies").fetchall()
    return sorted(r[0] for r in rows)


def get_company_id(name: str) -> int:
    """Return the *company_id* corresponding to *name* (case-insensitive)."""
    with _get_connection() as con:
        row = con.execute(
            "SELECT company_id FROM companies WHERE LOWER(name) = LOWER(?)", (name,)
        ).fetchone()
    if row is None:
        raise ValueError(f"Company '{name}' not found.")
    return int(row[0])


# ---------------------------------------------------------------------------
#   Income-statement retrieval tools
# ---------------------------------------------------------------------------


def get_revenue(company_id: int, year: int) -> int:
    """Return *revenue* (in millions USD) for the given company and fiscal year."""
    query = "SELECT revenue FROM income_statement WHERE company_id = ? AND year = ?"
    with _get_connection() as con:
        row = con.execute(query, (company_id, year)).fetchone()
    if row is None or row[0] is None:
        raise ValueError(f"Revenue for company_id={company_id}, year={year} not found.")
    return int(row[0])


# A mildly distracting tool (not needed for the final answer).

def get_operating_income(company_id: int, year: int) -> int:
    """Return operating income (millions USD). Mostly a red herring."""
    query = (
        "SELECT operating_income FROM income_statement WHERE company_id = ? AND year = ?"
    )
    with _get_connection() as con:
        row = con.execute(query, (company_id, year)).fetchone()
    if row is None or row[0] is None:
        raise ValueError(
            f"Operating income for company_id={company_id}, year={year} not found."
        )
    return int(row[0])


# ---------------------------------------------------------------------------
#   Balance-sheet retrieval tools
# ---------------------------------------------------------------------------


def get_current_assets(company_id: int, year: int) -> int:
    """Return current assets for the specified company and year."""
    return _get_balance_sheet_value(company_id, year, "current_assets")



def get_current_liabilities(company_id: int, year: int) -> int:
    """Return current liabilities for the specified company and year."""
    return _get_balance_sheet_value(company_id, year, "current_liabilities")


# Another distracting account fetcher

def get_goodwill(company_id: int, year: int) -> int:
    """Return goodwill (millions USD). Irrelevant to the target calculation."""
    return _get_balance_sheet_value(company_id, year, "goodwill")


# ---------------------------------------------------------------------------
#   Generic math helper tools (encourage multi-hop reasoning)
# ---------------------------------------------------------------------------


def subtract(minuend: float, subtrahend: float) -> float:
    """Return *minuend − subtrahend* with full precision."""
    return minuend - subtrahend


def average(values: List[float]) -> float:
    """Return the arithmetic mean of *values*. Raises if the list is empty."""
    if not values:
        raise ValueError("'values' must contain at least one element.")
    return sum(values) / len(values)


def ratio(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator* (raises on division by zero)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must not be zero.")
    return numerator / denominator


def round_to_one_decimal(value: float) -> float:
    """Round *value* to a single decimal place (e.g., 8.83 → 8.8)."""
    return round(value, 1)
