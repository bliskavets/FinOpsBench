"""
Augmented tools module exposing helper functions for the richer synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

All public callables defined in this file are intended to be callable by an
LLM-based agent via the smol-agents Tool interface.  They **hide** the raw SQL
layer so that the agent must reason in terms of higher-level business
concepts (vendors, categories, dates, arithmetic helpers, …).

Only a subset of the functions is actually required to reach the ground-truth
answer, but extra utilities are provided to create potential distraction
trajectories.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Database access helpers (internal) ----------------------------------------
# ---------------------------------------------------------------------------

_DB_FILE = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Return a connection to the SQLite database (defaults to packaged path)."""
    return sqlite3.connect(db_path or _DB_FILE)


# ---------------------------------------------------------------------------
# Public tool functions -----------------------------------------------------
# ---------------------------------------------------------------------------

# -- Exploration helpers ----------------------------------------------------

def list_receivable_categories() -> List[str]:
    """Return the human-readable names of all receivable categories tracked in
    the ledger (e.g. "ComponentSale", "RepairCredit", …).
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT category_name FROM ReceivableCategories ORDER BY category_name;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_vendors_for_category(category_name: str) -> List[str]:
    """Return the list of vendor names that have *any* receivable entries in the
    specified category.  Useful for decomposing a category total into its
    vendor-level building blocks.
    """
    query = (
        """
        SELECT DISTINCT v.vendor_name
          FROM Vendors v
          JOIN NonTradeReceivablesDetailed n ON n.vendor_id = v.vendor_id
          JOIN ReceivableCategories c       ON c.category_id = n.category_id
         WHERE c.category_name = ?
         ORDER BY v.vendor_name;
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (category_name,))
        rows = cur.fetchall()
    return [r[0] for r in rows]


# -- Fact retrievers --------------------------------------------------------

def get_vendor_receivable_amount(vendor_name: str, category_name: str, report_date: str) -> int:
    """Return *one* receivable amount (in millions) for the given triplet
    (vendor, category, date).

    Raises a ValueError if the combination does not exist (helps the agent
    detect bad branches).
    """
    query = (
        """
        SELECT n.amount_millions
          FROM NonTradeReceivablesDetailed n
          JOIN Vendors v              ON v.vendor_id = n.vendor_id
          JOIN ReceivableCategories c ON c.category_id = n.category_id
         WHERE v.vendor_name   = ?
           AND c.category_name = ?
           AND n.report_date   = ?;
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (vendor_name, category_name, report_date))
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No receivable found for vendor='{vendor_name}', category='{category_name}', date='{report_date}'"
        )
    return int(row[0])


def get_total_receivable_by_date_category(report_date: str, category_name: str) -> int:
    """Return the *aggregate* receivable amount (in millions) for **all** vendors
    within the specified category at the given reporting date.
    """
    query = (
        """
        SELECT SUM(n.amount_millions)
          FROM NonTradeReceivablesDetailed n
          JOIN ReceivableCategories c ON c.category_id = n.category_id
         WHERE n.report_date = ?
           AND c.category_name = ?;
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (report_date, category_name))
        total, = cur.fetchone()
    return int(total or 0)


# -- Irrelevant (noise) tool -------------------------------------------------

def get_other_financial_metric(report_date: str, metric_name: str) -> float:
    """Return the value of some *other* financial metric stored in the database
    (inventory turnover, quick ratio, …).  This tool is *not* needed for the
    main task but can mislead an uninformed agent.
    """
    query = "SELECT metric_value FROM OtherFinancials WHERE report_date = ? AND metric_name = ?;"
    with _get_connection() as conn:
        cur = conn.execute(query, (report_date, metric_name))
        row = cur.fetchone()
    if row is None:
        raise ValueError("Metric not found for supplied date/name combination.")
    return float(row[0])


# -- Arithmetic helpers -----------------------------------------------------

def aggregate_amounts(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integer amounts."""
    return sum(int(x) for x in amounts)


def calculate_difference(newer_amount: int, older_amount: int) -> int:
    """Return **(newer - older)**, keeping the units unchanged."""
    return int(newer_amount) - int(older_amount)
