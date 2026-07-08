"""
A richer set of *tools* that wrap the augmented SQLite database created by
`synthetic_db_generator_augmented.py`.  Each callable is a **tool** that an
LLM-style agent can invoke via function-calling.  No raw SQL access is exposed;
all queries are hidden behind these abstractions.

The database schema (recap)
--------------------------
1. fiscal_years(id, fiscal_year, start_date, end_date)
2. tax_benefit_balances(id, fiscal_year_id, balance_type, amount_thousands)
3. tax_benefit_movements(id, fiscal_year_id, category, amount_thousands)
4. jurisdictions(id, name, first_open_tax_year)

The key information needed to answer the target question (percentage change in
gross unrecognised tax benefits during FY-2011) is stored in table 2.  However,
that table references `fiscal_years` via a foreign-key, therefore an agent must
first resolve the *internal* fiscal-year id and only then fetch the opening and
closing balances – yielding a multi-hop reasoning path.

Several additional, partially relevant tools are provided as potential
"rabbit-holes" for the agent, thereby increasing the environment’s difficulty.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict, Union

DB_PATH = "synthetic_finance.db"  # single source of truth for the database file

###############################################################################
# Internal helper (NOT exposed as a tool)
###############################################################################

def _fetchone(query: str, params: tuple = ()) -> Union[int, str, None]:
    """Run a SELECT that must return exactly one row and one column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows – params=%s" % (params,))
    return row[0]


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT and return all rows (list of tuples)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# TOOLS EXPOSED TO AN AGENT
###############################################################################

def get_fiscal_year_id(fiscal_year: int) -> int:
    """
    Given a four-digit *fiscal_year* (e.g. 2011) return its internal identifier
    used throughout the database.

    Example
    -------
    >>> get_fiscal_year_id(2011)
    3  # (exact value depends on insertion order but is deterministic)
    """
    query = "SELECT id FROM fiscal_years WHERE fiscal_year = ?;"
    return int(_fetchone(query, (fiscal_year,)))


def get_balance_thousands(fiscal_year_id: int, balance_type: str) -> int:
    """
    Return the *amount_thousands* for the requested *balance_type*
    ('opening' or 'closing') associated with the supplied *fiscal_year_id*.

    Parameters
    ----------
    fiscal_year_id : int
        Surrogate key from the *fiscal_years* table.
    balance_type   : str
        Either 'opening' or 'closing' (case-insensitive accepted).
    """
    balance_type = balance_type.lower()
    if balance_type not in {"opening", "closing"}:
        raise ValueError("balance_type must be 'opening' or 'closing'")

    query = (
        "SELECT amount_thousands FROM tax_benefit_balances "
        "WHERE fiscal_year_id = ? AND balance_type = ?;"
    )
    return int(_fetchone(query, (fiscal_year_id, balance_type)))


def list_available_fiscal_years() -> List[int]:
    """Return a sorted list of all fiscal years present in the database."""
    rows = _fetchall("SELECT fiscal_year FROM fiscal_years ORDER BY fiscal_year;")
    return [r[0] for r in rows]


def get_movements_breakdown(fiscal_year_id: int) -> Dict[str, int]:
    """
    Return a dictionary mapping each *category* of movement to the disclosed
    *amount_thousands* for the given fiscal year.  This information **is not**
    required to answer the primary question but may help an agent perform
    sanity checks.
    """
    rows = _fetchall(
        "SELECT category, amount_thousands FROM tax_benefit_movements "
        "WHERE fiscal_year_id = ?;",
        (fiscal_year_id,),
    )
    return {cat: amt for cat, amt in rows}


def get_first_open_tax_year(jurisdiction: str) -> int:
    """
    For a given *jurisdiction* (case-insensitive), return the earliest tax year
    that remains open according to the disclosure.  This is a pure distractor.
    """
    query = "SELECT first_open_tax_year FROM jurisdictions WHERE LOWER(name) = LOWER(?);"
    return int(_fetchone(query, (jurisdiction,)))


def calculate_percentage_change(start_amount: Union[int, float], end_amount: Union[int, float]) -> float:
    """
    Compute and return the percentage change from *start_amount* to
    *end_amount*, rounded to one decimal place.

    Positive results indicate an increase, negative a decrease.  Division by
    zero raises ZeroDivisionError.
    """
    if start_amount == 0:
        raise ZeroDivisionError("start_amount cannot be zero when computing percentage change")
    pct = (end_amount - start_amount) / start_amount * 100
    return round(pct, 1)
