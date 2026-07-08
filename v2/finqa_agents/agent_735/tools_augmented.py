import sqlite3
from typing import List, Dict, Any, Optional

"""
Augmented Tools for Synthetic Finance Environment
=================================================
These tool abstractions sit on top of the *augmented* SQLite database that
is produced by `synthetic_db_generator_augmented.py`.  They intentionally
expose information in smaller pieces so that an agent must perform
multiple reasoning hops to get to the final answer.  A handful of extra
helper tools are also provided; they surface data that is *irrelevant* to
the target question so that an inattentive agent might be sidetracked.

Every tool is a **pure function**—it has no side-effects and simply
returns Python objects representing the requested data.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _dict_factory(cursor, row):
    """Convert SQLite row tuples to dictionaries keyed by column names."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


def _open_conn(row_factory: Optional[Any] = None) -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    if row_factory is not None:
        conn.row_factory = row_factory
    return conn

# ---------------------------------------------------------------------------
# Core tools (useful for solving the question)
# ---------------------------------------------------------------------------

def list_available_fiscal_years() -> List[str]:
    """Return a list of all fiscal years present in the database (sorted ascending)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT year FROM fiscal_year ORDER BY year ASC")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def list_metrics_available_for_year(year: str) -> List[str]:
    """Given a fiscal year, list all allowance metrics recorded for that year.

    Example:
        >>> list_metrics_available_for_year("2006")
        ['beginning_balance', 'charged_to_costs', 'deductions', 'ending_balance']
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT am.metric
        FROM allowance_metric am
        JOIN fiscal_year fy ON fy.id = am.fiscal_year_id
        WHERE fy.year = ?
        ORDER BY am.metric ASC
        """,
        (year,),
    )
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def fetch_metric_amount(year: str, metric_name: str) -> Optional[int]:
    """Return the *amount* (in millions) for a given metric in a given year.

    Parameters
    ----------
    year : str
        Fiscal year (e.g. "2004").
    metric_name : str
        One of the allowance metrics such as "beginning_balance".

    Returns
    -------
    Optional[int]
        The numeric value if present, otherwise ``None``.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT am.amount
        FROM allowance_metric am
        JOIN fiscal_year fy ON fy.id = am.fiscal_year_id
        WHERE fy.year = ? AND am.metric = ?
        LIMIT 1
        """,
        (year, metric_name),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# Convenience tool (single-hop solution, but not obviously superior) ---------

def get_all_metric_values(metric_name: str) -> Dict[str, int]:
    """Return a mapping {year: amount} for the specified metric across all years."""
    conn = _open_conn(row_factory=_dict_factory)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fy.year AS year, am.amount AS amount
        FROM allowance_metric am
        JOIN fiscal_year fy ON fy.id = am.fiscal_year_id
        WHERE am.metric = ?
        """,
        (metric_name,),
    )
    rows = cur.fetchall()
    conn.close()
    return {row["year"]: row["amount"] for row in rows}

# ---------------------------------------------------------------------------
# Distraction tools (not needed to answer the question)
# ---------------------------------------------------------------------------

def list_vendor_names(year: str) -> List[str]:
    """Return a list of vendor names with non-trade receivables in the given year."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT vr.vendor_name
        FROM vendor_receivables vr
        JOIN fiscal_year fy ON fy.id = vr.fiscal_year_id
        WHERE fy.year = ?
        ORDER BY vr.vendor_name ASC
        """,
        (year,),
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_total_vendor_receivables(year: str) -> float:
    """Return aggregate non-trade receivables for a fiscal year (in millions)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(vr.amount_millions), 0)
        FROM vendor_receivables vr
        JOIN fiscal_year fy ON fy.id = vr.fiscal_year_id
        WHERE fy.year = ?
        """,
        (year,),
    )
    total = cur.fetchone()[0]
    conn.close()
    return total


def list_derivative_contracts(year: str) -> List[Dict[str, Any]]:
    """Return derivative contract details for a fiscal year (irrelevant noise)."""
    conn = _open_conn(row_factory=_dict_factory)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT dc.contract_type, dc.notional_millions, dc.gain_loss_millions
        FROM derivative_contracts dc
        JOIN fiscal_year fy ON fy.id = dc.fiscal_year_id
        WHERE fy.year = ?
        ORDER BY dc.contract_type ASC
        """,
        (year,),
    )
    contracts = cur.fetchall()
    conn.close()
    return contracts