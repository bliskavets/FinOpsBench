import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Tuple, Dict, Any

"""
This is an augmented tool-suite that sits on top of the *augmented* synthetic
SQLite database produced by ``synthetic_db_generator_augmented.py``.

The overarching idea is to expose **task-level** affordances instead of raw SQL
so that an autonomous agent must discover the right sequence of abstractions.
Several additional (and potentially misleading) helpers are available – they
are *not* required to compute the final answer but they do resemble information
channels that often exist in genuine financial-analysis systems.  Choosing the
right tools therefore becomes part of the reasoning challenge.
"""

DB_PATH = "synthetic_finance.db"  # must match the path used by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple[Any, ...] = ()) -> Tuple:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Requested data not found in database")
    return rows[0]


# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def list_reporting_periods() -> List[str]:
    """Return **all** period labels present in the database sorted chronologically."""
    rows = _fetchall(
        "SELECT period_label FROM periods ORDER BY start_date;"
    )
    return [r[0] for r in rows]


def get_period_date_range(period_label: str) -> Tuple[str, str]:
    """Return the (start_date, end_date) ISO strings for *period_label*."""
    return _fetchone(
        "SELECT start_date, end_date FROM periods WHERE period_label = ?;",
        (period_label,),
    )


def get_purchase_types(period_label: str) -> List[str]:
    """List distinct *purchase_type* values recorded for the given period."""
    rows = _fetchall(
        """
        SELECT DISTINCT p.purchase_type
        FROM purchases p
        JOIN periods     pr ON pr.id = p.period_id
        WHERE pr.period_label = ?
        ORDER BY p.purchase_type;
        """,
        (period_label,),
    )
    return [r[0] for r in rows]


def get_total_shares_for_type(period_label: str, purchase_type: str) -> int:
    """Return the *total shares* bought in *period_label* for *purchase_type*."""
    value, = _fetchone(
        """
        SELECT shares
        FROM purchases p
        JOIN periods pr ON pr.id = p.period_id
        WHERE pr.period_label = ? AND p.purchase_type = ?;
        """,
        (period_label, purchase_type),
    )
    return int(value)


def get_average_price_for_type(period_label: str, purchase_type: str) -> float:
    """Return the *average price* paid per share for a particular purchase type."""
    value, = _fetchone(
        """
        SELECT avg_price
        FROM purchases p
        JOIN periods pr ON pr.id = p.period_id
        WHERE pr.period_label = ? AND p.purchase_type = ?;
        """,
        (period_label, purchase_type),
    )
    return float(value)


def compute_dollar_value(shares: int, avg_price: float) -> int:
    """Utility that multiplies *shares* × *avg_price* and rounds to whole USD."""
    val = (Decimal(shares) * Decimal(str(avg_price))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(val)

# ---------------------------------------------------------------------------
# Extra / potentially misleading helpers (not required but available)
# ---------------------------------------------------------------------------

def get_total_shares_all_types(period_label: str) -> int:
    """Return aggregate shares across *all* purchase types for the period.

    WARNING to an agent: the figure **includes** irrelevant purchase types such
    as employee tax-withholding and treasury management purchases – it will
    *not* match the figure requested by many audit questions.
    """
    value, = _fetchone(
        """
        SELECT SUM(shares)
        FROM purchases p
        JOIN periods pr ON pr.id = p.period_id
        WHERE pr.period_label = ?;
        """,
        (period_label,),
    )
    return int(value)


def get_board_authorisations() -> List[Dict[str, Any]]:
    """Return a historical list of board authorisations for share repurchases.
    Pure distraction – not needed for the specific question but realistic.
    """
    rows = _fetchall(
        "SELECT board_date, authorised_usd FROM authorisations ORDER BY board_date;"
    )
    return [{"board_date": r[0], "authorised_usd": r[1]} for r in rows]


def get_fx_rate(date_iso: str, currency: str) -> float:
    """Return the USD rate for *currency* on *date_iso*.  Not needed – distractor."""
    value, = _fetchone(
        "SELECT usd_rate FROM fx_rates WHERE date = ? AND currency = ?;",
        (date_iso, currency),
    )
    return float(value)
