import sqlite3
from functools import lru_cache
from typing import List, Tuple

"""
Augmented set of domain-specific tools that sit **on top of** the richer SQL
schema produced by `synthetic_db_generator_augmented.py`.

Agents are *not* given raw SQL access.  Instead they have to combine these
higher-level helpers to retrieve facts and derive the requested figure.
"""

DB_PATH = "synthetic_finance.db"  # default location created by the generator

###############################################################################
# ───────────────────────────── Helper utilities ──────────────────────────────
###############################################################################

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Fire a read-only query and return *all* rows (as tuples)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetchone(query: str, params: Tuple = ()):  # noqa: ANN001 – generic helper
    """Run a query expected to yield exactly one row; raise if not found."""
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Query returned 0 rows where exactly 1 was expected.")
    if len(rows) > 1:
        raise ValueError("Query returned more than 1 row where 1 was expected.")
    return rows[0]

###############################################################################
# ───────────────────────────── Public tool APIs ──────────────────────────────
###############################################################################

@lru_cache(maxsize=None)
def search_instruments(keyword: str) -> List[str]:
    """
    Return *names* of all instruments whose name contains ``keyword``
    (case-insensitive substring match).

    Example
    -------
    >>> search_instruments("commercial paper")
    ["Commercial Paper", "Commercial Paper – Europe"]
    """
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        """SELECT name FROM instrument WHERE LOWER(name) LIKE ? ORDER BY name""",
        (pattern,),
    )
    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def get_year_end_balance(instrument_name: str, year: int) -> Tuple[float, str]:
    """
    Retrieve the 31-December balance for *instrument_name* and *year*.

    Returns
    -------
    (amount: float, unit: str)
    """
    # Map name → id (cached via SQL)
    instr_row = _fetchone(
        "SELECT id FROM instrument WHERE name = ?", (instrument_name,),
    )
    instr_id = instr_row[0]

    date_str = f"{year}-12-31"
    bal_row = _fetchone(
        """
        SELECT amount, unit
        FROM balance
        WHERE instrument_id = ? AND report_date = ?
        """,
        (instr_id, date_str),
    )
    return bal_row[0], bal_row[1]


def convert_amount(amount: float, unit: str, to_unit: str = "billion") -> float:
    """
    Convert *amount* expressed in *unit* to *to_unit*.

    Currently supports conversions between *million* and *billion*.
    """
    src = unit.lower()
    dst = to_unit.lower()

    if src == dst:
        return amount

    if src == "million" and dst == "billion":
        return amount / 1_000.0

    if src == "billion" and dst == "million":
        return amount * 1_000.0

    raise ValueError(f"Unsupported conversion from {unit} to {to_unit}.")


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Return the percentage change from *old_value* → *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    return (new_value - old_value) / old_value * 100.0


###############################################################################
# What gets exported when someone does `from tools_augmented import *`
###############################################################################

__all__ = [
    "search_instruments",
    "get_year_end_balance",
    "convert_amount",
    "compute_percentage_change",
]