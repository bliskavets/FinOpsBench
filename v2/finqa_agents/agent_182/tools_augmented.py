"""tools_augmented.py
A richer collection of callable tools backed by the *augmented* synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

Design goals
------------
1. Preserve all functionality required to compute the answer to the NOL
   percentage question.
2. Introduce extra, finance-flavoured utilities that look useful but are
   actually irrelevant for this specific task (added complexity / traps).
3. Keep the public interface of every tool very explicit and
   human-readable so that an LLM agent can reason about which one to
   employ.

All numeric amounts returned by the tools are **in thousands of dollars**
unless otherwise noted.
"""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import List, Dict, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # database must exist prior to calling tools

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------


def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SQL statement and return *all* rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _run_query_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a query that is expected to return a single row."""
    rows = _run_query(query, params)
    return rows[0] if rows else None


# ---------------------------------------------------------------------------
# Core tools – *actually needed* to solve the NOL percentage question
# ---------------------------------------------------------------------------


def list_in_scope_period_labels() -> List[str]:
    """Return the labels of all period ranges that are flagged as in-scope
    for the company’s 20-year carry-forward window (in chronological order)."""
    rows = _run_query(
        "SELECT label FROM period_ranges WHERE in_scope = 1 ORDER BY start_year"
    )
    return [r[0] for r in rows]


def find_period_label(start_year: int, end_year: int) -> str:
    """Given a *start_year* and *end_year*, return the matching period label.
    Raises ``ValueError`` if the period does not exist.
    Example: ``find_period_label(2009, 2013) → '2009 to 2013'``"""
    row = _run_query_one(
        "SELECT label FROM period_ranges WHERE start_year = ? AND end_year = ?",
        (start_year, end_year),
    )
    if row is None:
        raise ValueError("No period matches the provided year range.")
    return row[0]


def get_nol_amount(period_label: str, jurisdiction: str = "federal") -> int:
    """Return the NOL amount (in thousands) for a *jurisdiction* within the
    given *period_label*.
    Jurisdiction default is 'federal'.
    Raises ``ValueError`` if the combination does not exist."""
    row = _run_query_one(
        """
        SELECT v.amount_thousands
        FROM nol_values AS v
        JOIN period_ranges AS p ON p.period_id = v.period_id
        WHERE p.label = ? AND v.jurisdiction = ?
        """,
        (period_label, jurisdiction),
    )
    if row is None:
        raise ValueError("NOL amount not found for the specified period/jurisdiction.")
    return row[0]


def calculate_percentage(part: int, whole: int, ndigits: int = 2) -> str:
    """Utility to convert *part* / *whole* to a percentage string with
    *ndigits* decimal places (default 2)."""
    if whole == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    pct = (part / whole) * 100.0
    return f"{pct:.{ndigits}f}%"


# ---------------------------------------------------------------------------
# Supplementary / distractor tools (NOT required for the target answer)
# ---------------------------------------------------------------------------


def list_supported_jurisdictions() -> List[str]:
    """Return every jurisdiction present in the *nol_values* table."""
    rows = _run_query("SELECT DISTINCT jurisdiction FROM nol_values ORDER BY jurisdiction")
    return [r[0] for r in rows]


def get_total_nol_for_jurisdiction(jurisdiction: str, in_scope_only: bool = True) -> int:
    """Aggregate NOL across either all or just in-scope periods for the given
    *jurisdiction*.  Returns the sum (in thousands)."""
    if in_scope_only:
        query = (
            """
            SELECT SUM(v.amount_thousands)
            FROM nol_values AS v
            JOIN period_ranges AS p ON p.period_id = v.period_id
            WHERE v.jurisdiction = ? AND p.in_scope = 1
            """
        )
    else:
        query = "SELECT SUM(amount_thousands) FROM nol_values WHERE jurisdiction = ?"
    row = _run_query_one(query, (jurisdiction,))
    return row[0] or 0


def get_tax_policy_changes(jurisdiction: str, since: str = "2000-01-01") -> List[Dict[str, str]]:
    """Return a list of tax policy change events *since* the provided ISO
    date (inclusive) for the chosen *jurisdiction*.  Each element is a
    mapping with keys: 'eff_date' and 'narrative'.  (Distractor.)"""
    rows = _run_query(
        """
        SELECT eff_date, narrative
        FROM tax_policy_changes
        WHERE jurisdiction = ? AND eff_date >= ?
        ORDER BY eff_date
        """,
        (jurisdiction, since),
    )
    return [{"eff_date": r[0], "narrative": r[1]} for r in rows]


def describe_jurisdiction(jurisdiction: str) -> str:
    """Return the textual description from *jurisdiction_info* table for the
    supplied jurisdiction code. (Purely informational.)"""
    row = _run_query_one(
        "SELECT description FROM jurisdiction_info WHERE jurisdiction = ?",
        (jurisdiction,),
    )
    return row[0] if row else "Unknown jurisdiction."