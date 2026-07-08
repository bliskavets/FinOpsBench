import sqlite3
from typing import List, Optional

"""
 tools_augmented.py
 ------------------
 A richer – and noisier – arsenal of tools that operate on the **augmented**
 synthetic_finance.db produced in the previous step.  None of the functions
 expose raw SQL but rather provide *just enough* abstractions for an agent to
 eventually obtain the number it needs (the 2007 long-term debt amount and the
 corresponding total) while forcing it to chain several calls.

 Notes for future agents (not for inclusion in the system prompt):
   • The shortest correct route is at least **three hops**:
       1. Resolve the category name to its internal id.
       2. Resolve the period label to its internal id.
       3. Fetch the amount for (category_id, period_id).
       4. Repeat for the TOTAL period, then compute the percentage.
   • A handful of unrelated helper tools are added to serve as red-herrings.
"""

DB_PATH = "synthetic_finance.db"  # default path – the generator writes here

# ---------------------------------------------------------------------------
# Low-level private helpers (not visible to the agent)
# ---------------------------------------------------------------------------

def _query_one(sql: str, params: tuple) -> Optional[tuple]:
    """Utility wrapper that returns the first row or None."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row


def _query_all(sql: str, params: tuple = ()) -> List[tuple]:
    """Utility wrapper that returns all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def list_obligation_categories() -> List[str]:
    """Return a list with the *names* of all obligation categories that exist
    in the database (e.g. "long-term debt obligations", "lease obligations", …)."""
    rows = _query_all("SELECT name FROM obligation_categories ORDER BY name;", ())
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Resolve a human-readable obligation *category* name into its internal id.

    Parameters
    ----------
    category_name : str
        The exact category name as returned by list_obligation_categories().

    Returns
    -------
    int
        Internal numeric id.  Raises ValueError if the category does not exist.
    """
    row = _query_one(
        "SELECT id FROM obligation_categories WHERE name = ? LIMIT 1;", (category_name,)
    )
    if row is None:
        raise ValueError(f"Unknown category: {category_name!r}")
    return row[0]


def list_periods() -> List[str]:
    """Return all accounting periods available in the obligations table (labels)."""
    rows = _query_all("SELECT label FROM periods ORDER BY sort_key;", ())
    return [r[0] for r in rows]


def get_period_id(period_label: str) -> int:
    """Resolve a period *label* (e.g. "2007", "total") into its internal id."""
    row = _query_one(
        "SELECT id FROM periods WHERE label = ? LIMIT 1;", (period_label,)
    )
    if row is None:
        raise ValueError(f"Unknown period label: {period_label!r}")
    return row[0]


def get_obligation_amount(category_id: int, period_id: int) -> float:
    """Return the monetary amount (in millions) for the given category-period
    pair.

    Parameters
    ----------
    category_id : int  – value obtained through get_category_id()
    period_id   : int  – value obtained through get_period_id()
    """
    row = _query_one(
        """
        SELECT amount_mn
        FROM obligations
        WHERE category_id = ? AND period_id = ?
        LIMIT 1;
        """,
        (category_id, period_id),
    )
    if row is None:
        raise ValueError("No obligation found for the specified (category_id, period_id).")
    return row[0]

# ---------------------------------------------------------------------------
# Math helpers (these purposefully duplicate the original ones so the agent
# must choose which variant to call.)
# ---------------------------------------------------------------------------

def calculate_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Return `part / whole` as a percentage string with the given precision."""
    if whole == 0:
        raise ZeroDivisionError("'whole' cannot be zero when computing percentage.")
    pct = (part / whole) * 100
    return f"{pct:.{precision}f}%"

# ---------------------------------------------------------------------------
# Distractor / noise tools (not useful for the current task) -----------------
# ---------------------------------------------------------------------------

def list_suppliers() -> List[str]:
    """Return the names of all suppliers registered in the database."""
    rows = _query_all("SELECT name FROM suppliers ORDER BY name;")
    return [r[0] for r in rows]


def get_total_contract_value(supplier_name: str) -> float:
    """Return the sum of contract_value for a supplier (irrelevant for the task)."""
    row = _query_one(
        """
        SELECT SUM(contract_value)
        FROM supplier_contracts AS sc
        JOIN suppliers AS s ON s.id = sc.supplier_id
        WHERE s.name = ?;
        """,
        (supplier_name,),
    )
    return row[0] or 0.0
