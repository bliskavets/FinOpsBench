"""tools_augmented.py
---------------------------------------------------------------------
High-level *domain* tools that operate on the augmented synthetic
`synthetic_finance.db` database produced in step 5.
Each function is intentionally designed so that an agent has to chain
several of them to retrieve the final answer (multi-hop reasoning).
Raw SQL access is *not* exposed – instead, the helper functions below
encapsulate frequently used business queries.
---------------------------------------------------------------------
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"

# ------------------------------------------------------------------
# Internal convenience helpers (NOT exposed to the agent)
# ------------------------------------------------------------------

def _rows(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run `query` and return *all* rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _row(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run `query` and return a *single* row (or None)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()

# ------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# ------------------------------------------------------------------

# 1️⃣  Income-statement related ------------------------------------------------

def list_income_statement_items(year: int, category: Optional[str] = None) -> List[Tuple[str, float]]:
    """
    Retrieve all income-statement items for a given `year`.

    Parameters
    ----------
    year : int
        Fiscal year of interest.
    category : str, optional
        If provided, only items whose *category* name equals this value
        (case-insensitive) are returned (e.g. "nonoperating", "revenue").

    Returns
    -------
    List[Tuple[str, float]]
        A list of `(item_name, amount_millions)` tuples.
    """
    if category is None:
        q = """
            SELECT item_name, amount_millions
            FROM income_statement_items
            WHERE year = ?;
        """
        rows = _rows(q, (year,))
    else:
        q = """
            SELECT isi.item_name, isi.amount_millions
            FROM income_statement_items AS isi
            JOIN financial_categories AS fc ON isi.category_id = fc.id
            WHERE isi.year = ? AND LOWER(fc.name) = LOWER(?);
        """
        rows = _rows(q, (year, category))
    return [(name, float(amt)) for name, amt in rows]


# 2️⃣  Tax-related -------------------------------------------------------------

def list_tax_items(year: int) -> List[Tuple[int, str]]:
    """
    List all tax items that were recorded in a specific `year`.

    Returns
    -------
    List[Tuple[int, str]]
        A list of `(tax_item_id, description)` tuples.  The `tax_item_id`
        can be used with `get_tax_item_components`.
    """
    q = "SELECT id, description FROM tax_items WHERE year = ?;"
    rows = _rows(q, (year,))
    return [(int(tid), desc) for tid, desc in rows]


def get_tax_item_components(tax_item_id: int, component_type: Optional[str] = None) -> List[Tuple[str, float]]:
    """
    Retrieve the individual components (e.g. benefit, expense) that belong
    to a *single* tax item.

    Parameters
    ----------
    tax_item_id : int
        Identifier previously obtained via `list_tax_items`.
    component_type : str, optional
        Filter rows by component type (e.g. "benefit").  Case-insensitive.

    Returns
    -------
    List[Tuple[str, float]]
        A list of `(component_type, amount_millions)` tuples.
    """
    if component_type is None:
        q = """
            SELECT component_type, amount_millions
            FROM tax_item_components
            WHERE tax_item_id = ?;
        """
        rows = _rows(q, (tax_item_id,))
    else:
        q = """
            SELECT component_type, amount_millions
            FROM tax_item_components
            WHERE tax_item_id = ? AND LOWER(component_type) = LOWER(?);
        """
        rows = _rows(q, (tax_item_id, component_type))
    return [(ctype, float(amt)) for ctype, amt in rows]


# 3️⃣  Generic numeric helper --------------------------------------------------

def compute_ratio_percentage(numerator: float, denominator: float) -> str:
    """
    Compute `numerator / denominator * 100` and return it formatted with one
    decimal place followed by a percent sign (e.g. "41.4%").

    Raises
    ------
    ZeroDivisionError
        If `denominator` equals zero.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    pct = (numerator / denominator) * 100.0
    return f"{pct:.1f}%"

# 4️⃣  Convenience aggregation (could be mis-used by an agent) ---------------

def sum_amounts(amounts: List[float]) -> float:
    """Return the numeric sum of a list of `amounts`.  Simple helper."""
    return float(sum(amounts))
