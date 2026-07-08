import os
import sqlite3
from typing import List, Dict, Tuple

"""
------------------------------------------------------------------------------
 tools_augmented.py
------------------------------------------------------------------------------
A richer, finance-flavoured toolset that exposes high-level primitives on top of
 the *augmented* synthetic_finance.db produced by
 synthetic_db_generator_augmented.py.  The goal is to require an agent to chain
 together several calls (and sift through some distractors) in order to compute
 the desired metric for the SpringSoft acquisition.

NOTE:  All amounts are stored *in thousands of USD* exactly as they appear in
       the SEC filing excerpt.  Callers should keep that unit-of-measure in
       mind when performing arithmetic.
------------------------------------------------------------------------------
"""

# ---------------------------------------------------------------------------
# DB helper utilities (NOT exported as tools) --------------------------------
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _query(sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
    """Run a read-only query and return the fetched rows."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def find_acquisition_ids_by_target(target_company: str) -> List[int]:
    """Return *all* acquisition IDs whose target_company matches the argument.
    Case-insensitive match; multiple IDs are returned to keep the API generic.
    """
    rows = _query(
        "SELECT id FROM acquisitions WHERE LOWER(target_company) = LOWER(?)", (target_company,)
    )
    return [row["id"] for row in rows]


def get_total_consideration_thousands(acquisition_id: int) -> int:
    """Return the total purchase consideration for the given acquisition ID."""
    rows = _query(
        "SELECT total_purchase_consideration_thousands FROM acquisitions WHERE id = ?",
        (acquisition_id,),
    )
    if not rows:
        raise ValueError(f"Acquisition ID {acquisition_id} not found")
    return int(rows[0][0])


def get_allocation_amount_thousands(acquisition_id: int, line_item: str) -> int:
    """Retrieve an individual line-item amount (in thousands) for an acquisition."""
    rows = _query(
        """
        SELECT amount_thousands
          FROM allocation_items
         WHERE acquisition_id = ?
           AND LOWER(line_item) = LOWER(?)
        """,
        (acquisition_id, line_item),
    )
    if not rows:
        raise ValueError(
            f"Line-item '{line_item}' not found for acquisition {acquisition_id}"
        )
    return int(rows[0][0])


def list_intangible_breakdown(acquisition_id: int) -> List[Dict]:
    """Return the granular identifiable intangible asset break-down for an acquisition.
    The function is *not* strictly necessary to solve the percentage question but
    offers potentially distracting detail resembling what analysts might explore.
    """
    rows = _query(
        """
        SELECT intang_type, amort_years, amount_thousands
          FROM intangible_details
         WHERE acquisition_id = ?
        """,
        (acquisition_id,),
    )
    return [dict(r) for r in rows]


def sum_amounts(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integers."""
    return sum(amounts)


def calculate_percentage(part: int, whole: int) -> str:
    """Return `part / whole` as a percentage string rounded to the nearest integer."""
    if whole == 0:
        raise ValueError("'whole' cannot be zero when computing a percentage")
    return f"{round(part / whole * 100)}%"


# A small grab-bag of extra (potentially distracting) helpers -----------------

def list_allocation_line_items(acquisition_id: int) -> List[str]:
    """List *all* line_item descriptors that exist for the specified acquisition."""
    rows = _query(
        "SELECT line_item FROM allocation_items WHERE acquisition_id = ?",
        (acquisition_id,),
    )
    return [row[0] for row in rows]


def get_average_amort_years_for_intangibles(acquisition_id: int) -> float:
    """Return the average amortisation period for identifiable intangible assets.
    Purely a distractor; not needed for the core calculation.
    """
    rows = _query(
        "SELECT AVG(amort_years) FROM intangible_details WHERE acquisition_id = ?",
        (acquisition_id,),
    )
    return float(rows[0][0]) if rows else 0.0


# ---------------------------------------------------------------------------
# Export list for smol-agents runtime ----------------------------------------
# ---------------------------------------------------------------------------
__all__ = [
    # Primary path to the answer
    "find_acquisition_ids_by_target",
    "get_total_consideration_thousands",
    "get_allocation_amount_thousands",
    "sum_amounts",
    "calculate_percentage",
    # Supplementary / distractor tools
    "list_intangible_breakdown",
    "list_allocation_line_items",
    "get_average_amort_years_for_intangibles",
]
