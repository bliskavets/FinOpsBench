import sqlite3
from typing import List, Dict

"""
A richer collection of helper functions ("tools") that operate on the
**augmented** synthetic Finance database.  The intent is to give an agent a
variety of building blocks—some crucial, some distracting—so that it must pick
an appropriate chain of calls to reach the correct solution.

* All monetary values are stored / returned in **thousands of U.S. dollars**.
* The default database file name is `synthetic_finance.db` as produced by
  `synthetic_db_generator_augmented.py`.

The core hops an agent needs to perform to solve the target question are:
1. Identify which captions are tax-related.
2. Retrieve the amounts for those captions in the requested year (2011).
3. Sum the amounts.
4. Retrieve the subtotal labelled "prepaid_and_other_current_assets" for 2011.
5. Calculate the percentage share.

Several additional helper tools are provided that surface irrelevant
information (e.g., totals for overall current assets) so that the environment
is not trivially navigable.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _connect():
    """Return a fresh connection to the sqlite database (read-only)."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Tax-related discovery utilities (critical path)
# ---------------------------------------------------------------------------

def get_tax_related_captions() -> List[str]:
    """Return a list of captions that are flagged as tax-related in the DB."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT caption
        FROM line_item
        WHERE is_tax_related = 1
        ORDER BY caption
        """
    )
    captions = [row[0] for row in cur.fetchall()]
    conn.close()
    return captions


def is_caption_tax_related(caption: str) -> bool:
    """Check whether *caption* is marked tax-related (True/False)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT is_tax_related FROM line_item WHERE caption = ?
        """,
        (caption,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Caption '{caption}' not found in database.")
    return bool(row[0])


# ---------------------------------------------------------------------------
# Amount retrieval utilities (critical path)
# ---------------------------------------------------------------------------

def get_amount_for_caption(year: int, caption: str) -> int:
    """Return the *amount_kusd* for a given caption and year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT sd.amount_kusd
        FROM statement_detail sd
        JOIN line_item li ON li.id = sd.line_item_id
        WHERE sd.year = ? AND li.caption = ?
        """,
        (year, caption),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No amount found for caption '{caption}' in year {year}.")
    return row[0]


def get_amounts_for_captions(year: int, captions: List[str]) -> Dict[str, int]:
    """Return a mapping *caption -> amount_kusd* for the requested captions."""
    return {c: get_amount_for_caption(year, c) for c in captions}


# ---------------------------------------------------------------------------
# Totals / denominators (critical & distracting)
# ---------------------------------------------------------------------------

def get_prepaid_and_other_current_assets_total(year: int) -> int:
    """Return the subtotal labelled 'prepaid_and_other_current_assets'."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT total_kusd
        FROM statement_totals
        WHERE year = ? AND statement_type = 'prepaid_and_other_current_assets'
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"Subtotal 'prepaid_and_other_current_assets' not found for {year}.")
    return row[0]


def get_overall_current_assets_total(year: int) -> int:
    """Return the broader *current_assets_total* (a potential red herring)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT total_kusd
        FROM statement_totals
        WHERE year = ? AND statement_type = 'current_assets_total'
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"'current_assets_total' not available for year {year}.")
    return row[0]

# ---------------------------------------------------------------------------
# Convenience math helper (optional but lengthens tool chain)
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: int, denominator: int) -> str:
    """Return `round(numerator/denominator*100)` formatted with a '%' suffix."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must not be zero when computing a percentage.")
    pct = round((numerator / denominator) * 100)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# __all__ for explicit export
# ---------------------------------------------------------------------------

__all__ = [
    "get_tax_related_captions",
    "is_caption_tax_related",
    "get_amount_for_caption",
    "get_amounts_for_captions",
    "get_prepaid_and_other_current_assets_total",
    "get_overall_current_assets_total",
    "calculate_percentage",
]