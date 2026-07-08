"""tools_augmented.py

Augmented tool-set for interacting with the **augmented** synthetic_finance.db
created by *synthetic_db_generator_augmented.py*.

Schema recap (all plural):
  companies(id, name)
  statements(id, company_id, year, type)
  statement_items(id, statement_id, item_name, amount, unit)
    – unit ∈ {"million", "billion"}

All helper functions are purposely kept **generic** so that an agent must
chain together several calls to reach the answer.  No single tool reveals the
final numeric ratio.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed in __all__)
# ---------------------------------------------------------------------------

def _run_query(q: str, params: Tuple = ()):  # noqa: D401 – simple helper
    """Run *q* against the finance DB and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        rows = conn.execute(q, params).fetchall()
    finally:
        conn.close()
    return rows


def _fetchone(q: str, params: Tuple = ()):
    rows = _run_query(q, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

# 1 ──────────────────────────────────────────────────────────────────────────

def list_companies() -> List[str]:
    """Return the names of all companies stored in the database."""
    rows = _run_query("SELECT name FROM companies ORDER BY name ASC;")
    return [r[0] for r in rows]

# 2 ──────────────────────────────────────────────────────────────────────────

def list_statement_types(company_name: str, year: int) -> List[str]:
    """Return all statement **types** (e.g. 'cashflow') available for the
    given company/year.
    """
    rows = _run_query(
        """
        SELECT DISTINCT type
          FROM statements  s
          JOIN companies   c ON c.id = s.company_id
         WHERE c.name = ? AND s.year = ?
         ORDER BY type;
        """,
        (company_name, year),
    )
    return [r[0] for r in rows]

# 3 ──────────────────────────────────────────────────────────────────────────

def list_items_in_statement(company_name: str, year: int, statement_type: str) -> List[str]:
    """Return the *item_name*s stored in the specified statement."""
    rows = _run_query(
        """
        SELECT si.item_name
          FROM statement_items si
          JOIN statements      s  ON s.id = si.statement_id
          JOIN companies       c  ON c.id = s.company_id
         WHERE c.name = ? AND s.year = ? AND s.type = ?
         ORDER BY si.item_name;
        """,
        (company_name, year, statement_type),
    )
    return [r[0] for r in rows]

# 4 ──────────────────────────────────────────────────────────────────────────

def fetch_item_amount(
    company_name: str,
    year: int,
    statement_type: str,
    item_name: str,
    as_unit: str = "raw",  # 'raw' | 'million' | 'billion'
) -> float:
    """Return the numeric amount for *item_name*.

    Parameters
    ----------
    as_unit : str, optional
        - "raw"     → keep stored numeric value (no unit conversion)
        - "million" → convert the stored value to *million* USD
        - "billion" → convert the stored value to *billion* USD
    """
    row = _fetchone(
        """
        SELECT si.amount, si.unit
          FROM statement_items si
          JOIN statements      s  ON s.id = si.statement_id
          JOIN companies       c  ON c.id = s.company_id
         WHERE c.name = ? AND s.year = ? AND s.type = ? AND si.item_name = ?
        """,
        (company_name, year, statement_type, item_name),
    )
    if row is None:
        raise ValueError(
            f"Item '{item_name}' not found for {company_name} {statement_type} {year}."
        )
    amount, stored_unit = row
    if as_unit == "raw":
        return float(amount)
    return _convert_unit(float(amount), stored_unit, as_unit)

# 5 ──────────────────────────────────────────────────────────────────────────

def compute_ratio(numerator: float, denominator: float, precision: int = 2) -> float:
    """Return *numerator / denominator* rounded to *precision* decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero while computing a ratio.")
    return round(numerator / denominator, precision)

# 6 ──────────────────────────────────────────────────────────────────────────

def _convert_unit(value: float, from_unit: str, to_unit: str) -> float:
    """Convert *value* between 'million' and 'billion'."""
    if from_unit == to_unit:
        return value
    if from_unit == "million" and to_unit == "billion":
        return value / 1_000
    if from_unit == "billion" and to_unit == "million":
        return value * 1_000
    raise ValueError(f"Unsupported unit conversion: {from_unit} → {to_unit}")

# 7 ──────────────────────────────────────────────────────────────────────────
# A *distractor* tool that is **not** required for the main question but may
# look tempting to an uninformed agent.
# ---------------------------------------------------------------------------

def get_average_item_across_years(company_name: str, item_name: str, as_unit: str = "billion") -> float:
    """Return the average *item_name* amount from **all** years for a company.

    This tool is irrelevant to the target ratio but can mislead an agent that
    does not pay close attention to the year filter.
    """
    rows = _run_query(
        """
        SELECT si.amount, si.unit
          FROM statement_items si
          JOIN statements      s  ON s.id = si.statement_id
          JOIN companies       c  ON c.id = s.company_id
         WHERE c.name = ? AND si.item_name = ?
        """,
        (company_name, item_name),
    )
    if not rows:
        raise ValueError(f"No records for item '{item_name}' at {company_name}.")
    total = 0.0
    for amt, unit in rows:
        total += _convert_unit(float(amt), unit, as_unit)
    return total / len(rows)

# ---------------------------------------------------------------------------
# Neatly expose names for `from tools_augmented import *`
# ---------------------------------------------------------------------------
__all__ = [
    "list_companies",
    "list_statement_types",
    "list_items_in_statement",
    "fetch_item_amount",
    "compute_ratio",
    "get_average_item_across_years",  # noisy / distractor tool
]
