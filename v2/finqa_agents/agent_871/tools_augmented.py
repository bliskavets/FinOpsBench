"""tools_augmented.py
---------------------------------------------------------------------
High-level, human-readable helper functions ("tools") that expose the
information stored inside the *augmented* synthetic finance database.
Each tool is intended to be called by an LLM-based agent.  The tools hide
SQL details and provide small, composable building blocks so that the
agent must combine several calls (multi-hop reasoning) to reach the final
answer.
---------------------------------------------------------------------
A quick glance at the relational model created by
synthetic_db_generator_augmented.py

    fiscal_quarters      1 ──► *  fiscal_months     1 ──► *  repurchase_transactions

Only a subset of the columns are exposed via the tools.
---------------------------------------------------------------------
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Any, Optional

# ------------------------------------------------------------------
# Internal helper – NOT exposed to the agent
# ------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"  # default path used by the generator


def _get_conn(db_path: str = _DB_PATH):
    """Return a fresh SQLite connection to the augmented synthetic DB."""
    return sqlite3.connect(db_path)


# ------------------------------------------------------------------
# Public tools (visible to the agent)
# ------------------------------------------------------------------

# --- 1) Quarter-level helpers -------------------------------------

def describe_quarter_by_end_date(end_date: str) -> Optional[Dict[str, Any]]:
    """Given an ISO date string (YYYY-MM-DD) representing *end_date*, return a
    dictionary with the quarter's database `id`, its `label`, and its
    `start_date` / `end_date`.  If no matching quarter exists, return None.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, label, start_date, end_date
        FROM   fiscal_quarters
        WHERE  end_date = ?;
        """,
        (end_date,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return {
        "id": row[0],
        "label": row[1],
        "start_date": row[2],
        "end_date": row[3],
    }


# --- 2) Month-level helpers ---------------------------------------

def list_months_for_quarter(quarter_id: int) -> List[Dict[str, Any]]:
    """Return a list of dictionaries describing the fiscal months that belong
    to *quarter_id*.  Each dictionary has keys: `id`, `label`, `start_date`,
    `end_date`.  The list is ordered chronologically (by `start_date`)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, label, start_date, end_date
        FROM   fiscal_months
        WHERE  quarter_id = ?
        ORDER  BY start_date ASC;
        """,
        (quarter_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "label": r[1],
            "start_date": r[2],
            "end_date": r[3],
        }
        for r in rows
    ]


# --- 3) Repurchase information ------------------------------------

def total_shares_repurcased_for_month(month_id: int) -> int:
    """Return *total* number of shares repurchased during the fiscal month
    identified by *month_id* (sums over the individual transactions)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(shares)
        FROM   repurchase_transactions
        WHERE  month_id = ?;
        """,
        (month_id,),
    )
    total = cur.fetchone()[0]
    conn.close()
    return int(total or 0)


def total_shares_repurcased_for_quarter(quarter_id: int) -> int:
    """Return the aggregate number of shares repurchased over the entire
    quarter.  This helper is *not* strictly necessary to obtain the final
    answer and can be considered a potential distraction (the agent must
    still divide by the number of months to get the per-month average)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(rt.shares)
        FROM   repurchase_transactions rt
        JOIN   fiscal_months m ON m.id = rt.month_id
        WHERE  m.quarter_id = ?;
        """,
        (quarter_id,),
    )
    total = cur.fetchone()[0]
    conn.close()
    return int(total or 0)


# --- 4) Generic math helper ---------------------------------------

def floor_average(int_list: List[int]) -> Optional[int]:
    """Return the floor division average (sum // n) of the supplied list.  If
    the list is empty, return None."""
    if not int_list:
        return None
    return sum(int_list) // len(int_list)


# --- 5) Completely unrelated *dividend* data (distractor) ----------

def list_dividend_payments_between(start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """Return a list of dividend payments whose *record_date* falls between
    the supplied start/end ISO dates.  Each dict has `record_date`,
    `payment_date`, and `cash_amount`.  This information has NO bearing on
    the repurchase question but may tempt an unwary agent."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT record_date, payment_date, cash_amount
        FROM   dividend_payments
        WHERE  record_date >= ? AND record_date <= ?
        ORDER  BY record_date ASC;
        """,
        (start_date, end_date),
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "record_date": r[0],
            "payment_date": r[1],
            "cash_amount": r[2],
        }
        for r in rows
    ]


# Expose the names that should be importable when doing `from tools_augmented
# import *`.  (Helpful for linting / public API clarity.)
__all__ = [
    "describe_quarter_by_end_date",
    "list_months_for_quarter",
    "total_shares_repurcased_for_month",
    "total_shares_repurcased_for_quarter",
    "floor_average",
    "list_dividend_payments_between",
]