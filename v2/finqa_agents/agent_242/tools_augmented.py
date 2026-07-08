"""tools_augmented.py
A richer set of tools built on top of the *augmented* synthetic_finance.db
schema.  The design goal is to require multiple hops to obtain the information
needed for the target question while exposing several extra (distracting)
capabilities that are *not* necessary to solve it.

Key public tools
================
1. list_afudc_categories()
   Return the full catalogue of AFUDC‐related fund categories (code + text).

2. search_afudc_categories(keyword: str)
   Helper that performs a case-insensitive substring search on the *full_name*
   field of AFUDC categories and returns matching category *codes*.  The agent
   can use human-readable words (e.g. "borrowed" or "other funds") to discover
   the required codes ("BORR", "OTHR", …).

3. get_afudc_allowance(year: int, category_code: str)
   Once the agent knows the *code*, this tool retrieves the numerical amount
   recorded in *afudc_allowances* for the requested fiscal year.

4. compute_percentage(numerator, denominator)
5. format_as_percentage(value, decimals=1)
   Simple arithmetic/formatting utilities identical to those exposed in the
   basic toolset.

Distractor tools (not required, but potentially tempting):
---------------------------------------------------------
* get_department_headcount(dept_code)
* get_random_fin_metric(year, metric_name)
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Dict, Union

# ---------------------------------------------------------------------------
# Database connection (shared by all tools)
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
_connection = sqlite3.connect(_DB_PATH)
_connection.row_factory = sqlite3.Row


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_afudc_category_rows() -> List[sqlite3.Row]:
    """Return *all* rows of fund_categories that belong to the AFUDC
    classification.  Cached in memory for efficiency because the dataset is
    tiny.
    """
    cur = _connection.execute(
        """
        SELECT id, code, full_name
        FROM fund_categories
        WHERE classification = 'AFUDC'
        ORDER BY code
        """
    )
    return cur.fetchall()


def _category_code_to_id(code: str) -> int:
    """Translate a category *code* (e.g. "BORR") to its internal integer
    primary key (id).  Raises ValueError if the code does not exist or does
    not belong to the AFUDC classification."""
    sql = """
        SELECT id
        FROM fund_categories
        WHERE code = ? AND classification = 'AFUDC'
    """
    cur = _connection.execute(sql, (code.upper(),))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown or non-AFUDC category code: '{code}'.")
    return int(row["id"])


def _query_single_allowance(year: int, category_id: int) -> float:
    sql = """
        SELECT amount
        FROM afudc_allowances
        WHERE fiscal_year = ? AND category_id = ?
    """
    cur = _connection.execute(sql, (year, category_id))
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No AFUDC allowance found for year={year}, category_id={category_id}."
        )
    return float(row["amount"])


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# ---------------------------------------------------------------------------


def list_afudc_categories() -> List[Dict[str, str]]:
    """Return a list of dictionaries describing every AFUDC fund category.

    Each dictionary has the keys: `code` and `full_name`.
    """
    rows = _get_afudc_category_rows()
    return [{"code": row["code"], "full_name": row["full_name"]} for row in rows]


def search_afudc_categories(keyword: str) -> List[str]:
    """Case-insensitive substring search on AFUDC *full_name*.

    Parameters
    ----------
    keyword : str
        A word or phrase such as "borrowed" or "other funds".

    Returns
    -------
    List[str]
        A list of category *codes* (e.g. ["BORR", "OTHR"]).  May be empty if
        nothing matches.
    """
    keyword_lower = keyword.lower()
    matches = [row["code"] for row in _get_afudc_category_rows() if keyword_lower in row["full_name"].lower()]
    return matches


def get_afudc_allowance(year: int, category_code: str) -> float:
    """Retrieve the AFUDC allowance amount (in millions of dollars).

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2015).
    category_code : str
        Short code such as "BORR" or "OTHR".  The code is *case-insensitive*.
    """
    category_id = _category_code_to_id(category_code)
    return _query_single_allowance(year, category_id)


# ---------- Generic utilities (same as in the basic toolset) ----------------


def compute_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Return (numerator / denominator) * 100 as a float."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    return (numerator / denominator) * 100.0


def format_as_percentage(value: Union[int, float], decimals: int = 1) -> str:
    """Format a numeric value as a percentage string with a trailing % sign."""
    format_spec = f"{{:.{decimals}f}}%"
    return format_spec.format(value)


# ---------------------------------------------------------------------------
# Distractor tools (not required for the main task)
# ---------------------------------------------------------------------------


def get_department_headcount(dept_code: str) -> int:
    """Return current head-count for the requested department code (e.g. "ENG")."""
    cur = _connection.execute(
        "SELECT headcount FROM departments WHERE dept_code = ?;", (dept_code.upper(),)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown department code: '{dept_code}'.")
    return int(row["headcount"])


def get_random_fin_metric(year: int, metric_name: str) -> float:
    """Return an unrelated random financial metric – purely a distraction."""
    cur = _connection.execute(
        """
        SELECT value
        FROM random_fin_metrics
        WHERE fiscal_year = ? AND metric_name = ?
        """,
        (year, metric_name),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("Metric not found; likely not important anyway.")
    return float(row["value"])
