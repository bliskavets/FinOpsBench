"""tools_augmented.py

A richer set of human-friendly helper functions that sit on top of the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

The design goal is to expose granular utilities so that an LLM agent must stitch together several tool
calls to retrieve the numbers required to compute the percentage change in the *annual* Redeemable
Non-controlling Interests (RNCI) balance from 2008 → 2009.

Alongside the truly useful tools, we also publish a handful of distractions / partial information utilities
intended to create a more challenging reasoning space for the agent.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Union

DB_PATH = "synthetic_finance.db"  # default location used by the generators

# ---------------------------------------------------------------------------
# ---------------------------  LOW-LEVEL HELPERS  ---------------------------
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run *query* against the database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Tuple | None:
    """Run *query* and return the first row, or *None* if no rows were returned."""
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# -----------------------------  CORE TOOLS  --------------------------------
# ---------------------------------------------------------------------------

def list_report_types() -> List[str]:
    """Return the distinct report types (e.g. 'annual', 'quarter_Q4') available in the DB."""
    rows = _fetchall("SELECT DISTINCT report_type FROM reports")
    return sorted(r[0] for r in rows)


def list_years(report_type: str = "annual") -> List[int]:
    """Return years for which the specified *report_type* exists."""
    rows = _fetchall(
        "SELECT DISTINCT year FROM reports WHERE report_type = ? ORDER BY year", (report_type,)
    )
    return [r[0] for r in rows]


def get_annual_report_id(year: int) -> int:
    """Return the *report_id* of the **annual** report for the given *year*.

    Raises
    ------
    ValueError
        If no annual report for that year exists.
    """
    row = _fetchone(
        "SELECT report_id FROM reports WHERE year = ? AND report_type = 'annual'", (year,)
    )
    if row is None:
        raise ValueError(f"No annual report found for year {year}.")
    return int(row[0])


def get_balance_sheet_amount(report_id: int, item_name: str) -> int:
    """Return the dollar *amount_usd* for *item_name* (e.g. 'redeemable_noncontrolling_interests')
    stored in **balance_sheet_items** for the specified *report_id*.

    Raises
    ------
    ValueError
        If the item is not found for the report.
    """
    row = _fetchone(
        """
        SELECT amount_usd
        FROM balance_sheet_items
        WHERE report_id = ? AND item_name = ?
        """,
        (report_id, item_name),
    )
    if row is None:
        raise ValueError(
            f"Item '{item_name}' not present in balance_sheet_items for report_id {report_id}."
        )
    return int(row[0])


def calculate_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Compute the percent change from *old_value* → *new_value* using (new-old)/old*100."""
    old_value = float(old_value)
    new_value = float(new_value)
    if old_value == 0:
        raise ZeroDivisionError("old_value is zero – cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# ---------------------------  DECOY / PARTIAL  -----------------------------
# ---------------------------------------------------------------------------

def list_quarterly_report_ids(year: int) -> List[int]:
    """Return *report_id*s for all quarterly reports (Q1..Q4) for the given year.
    These values are **not** useful to compute the RNCI percentage change but
    might lure the unwary agent into a dead-end.
    """
    rows = _fetchall(
        "SELECT report_id FROM reports WHERE year = ? AND report_type LIKE 'quarter_%'", (year,)
    )
    return [r[0] for r in rows]


def get_income_statement_amount(report_id: int, item_name: str) -> int:
    """Return the *amount_usd* for *item_name* in **income_statement_items** for the given report_id.

    This tool is intentionally **irrelevant** for the final answer, acting solely as a distraction.
    """
    row = _fetchone(
        """
        SELECT amount_usd
        FROM income_statement_items
        WHERE report_id = ? AND item_name = ?
        """,
        (report_id, item_name),
    )
    if row is None:
        raise ValueError(
            f"Item '{item_name}' not present in income_statement_items for report_id {report_id}."
        )
    return int(row[0])


# The public interface of the module (which functions count as tools)
__all__ = [
    "list_report_types",
    "list_years",
    "get_annual_report_id",
    "get_balance_sheet_amount",
    "calculate_percentage_change",
    # decoys
    "list_quarterly_report_ids",
    "get_income_statement_amount",
]