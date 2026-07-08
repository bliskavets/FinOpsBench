import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import List, Tuple, Optional

"""
This module exposes a *richer* toolset that sits on top of the augmented
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.
The public functions below are the ONLY surface that the LLM agent will be able
to access; they deliberately provide partial capabilities so that answering the
question requires several steps (category discovery ➜ numerical retrieval ➜
percentage calculation).
"""

DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers — NOT visible to the agent
###############################################################################

def _with_conn():
    """Context-manager–style helper yielding a SQLite cursor with FK support."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()
    try:
        yield cur
    finally:
        conn.commit()
        conn.close()


def _fetch_one(sql: str, params: Tuple) -> Optional[sqlite3.Row]:
    with _with_conn() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def _fetch_all(sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
    with _with_conn() as cur:
        cur.execute(sql, params)
        return cur.fetchall()

###############################################################################
# Public tools – registered with the agent
###############################################################################

def list_available_categories() -> List[Tuple[int, str]]:
    """Return every (category_id, category_name) pair known in the DB.

    An agent can inspect this list to discover the identifier it needs for
    subsequent numerical look-ups.
    """
    rows = _fetch_all("SELECT id, name FROM categories ORDER BY name")
    return [(r["id"], r["name"]) for r in rows]


def find_category_id(name_keyword: str) -> int:
    """Find the *unique* category_id whose name contains the case-insensitive
    `name_keyword`.  If multiple / zero matches are found, an error is raised.
    """
    rows = _fetch_all(
        "SELECT id FROM categories WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'",
        (name_keyword,),
    )
    if len(rows) == 0:
        raise ValueError(f"No category matches keyword '{name_keyword}'.")
    if len(rows) > 1:
        raise ValueError(
            f"Keyword '{name_keyword}' is ambiguous; matches {len(rows)} categories."
        )
    return rows[0]["id"]


def get_annual_surplus(year: int, category_id: int) -> float:
    """Return the statutory *annual* surplus (million USD) for a given year & category.

    This deliberately requires the *numeric* `category_id` instead of a name to
    force the agent to resolve the identifier first.
    """
    row = _fetch_one(
        """
        SELECT amount FROM statutory_surplus_annual
        WHERE year = ? AND category_id = ?
        """,
        (year, category_id),
    )
    if row is None:
        raise ValueError(f"No annual surplus for year={year}, category_id={category_id}.")
    return float(row["amount"])


def get_total_surplus_for_year(year: int) -> float:
    """Convenience helper that retrieves the *total* statutory surplus for `year`."""
    total_id = find_category_id("total")
    return get_annual_surplus(year, total_id)


def compute_percentage(numerator: float, denominator: float, precision: int = 1) -> str:
    """Return `numerator / denominator` as a percentage string rounded to `precision`.

    Example: compute_percentage(8069, 15226, 1) -> "53.0%"
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero to compute percentage.")
    pct = Decimal(numerator) / Decimal(denominator) * 100
    quant = '1' if precision == 0 else '0.' + '0' * (precision - 1) + '1'
    pct = pct.quantize(Decimal(quant), rounding=ROUND_HALF_UP)
    return f"{pct}%"

###############################################################################
# Distractor tools — they look useful but are *not* required for the answer
###############################################################################

def get_quarterly_surplus(year: int, quarter: int, category_id: int) -> float:
    """Return the statutory surplus for a single quarter (potential red herring)."""
    row = _fetch_one(
        """
        SELECT amount FROM statutory_surplus_quarterly
        WHERE year = ? AND quarter = ? AND category_id = ?
        """,
        (year, quarter, category_id),
    )
    if row is None:
        raise ValueError(
            f"No quarterly surplus for year={year}, Q{quarter}, category_id={category_id}."
        )
    return float(row["amount"])

__all__ = [
    "list_available_categories",
    "find_category_id",
    "get_annual_surplus",
    "get_total_surplus_for_year",
    "compute_percentage",
    # distractor
    "get_quarterly_surplus",
]
