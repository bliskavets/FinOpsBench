"""Augmented tool-set that operates on the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

The goal of this module is to expose ONLY carefully-designed, high-level
functions that an autonomous agent can chain together to obtain the correct
answer – while at the same time adding a few irrelevant/decoy helpers that may
lead the agent astray if used incautiously.

NOTE 1:  No raw SQL interface is exposed – every public function performs a
        complete logical unit of work so that the agent has to think in terms
        of domain concepts (years, categories, percentages, …).

NOTE 2:  The authoritative figures for this task live under the *core*
        category.  Other categories ("misc", "regional", …) contain noise.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Internal helpers – *not* exposed to the agent
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _query_single_value(sql: str, params: tuple) -> Optional[int]:
    """Run *sql* with *params* and return first column of first row (or None)."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None


def _query_rows(sql: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools – these are the ONLY functions an agent can import & call
# ---------------------------------------------------------------------------

# 1. Discovery helpers -------------------------------------------------------

def list_available_years() -> List[str]:
    """Return all year labels present in the database (order is undefined)."""
    rows = _query_rows("SELECT year_label FROM years")
    return [r[0] for r in rows]


def list_categories() -> List[str]:
    """Return all category names present in the database (order is undefined)."""
    rows = _query_rows("SELECT name FROM categories")
    return [r[0] for r in rows]

# 2. Core data access --------------------------------------------------------

def get_receipt_amount(year_label: str, category_name: str) -> int:
    """Return the amount (in *thousands* USD) for a given year & category.

    Parameters
    ----------
    year_label : str
        Examples: "2004", "total", "thereafter".
    category_name : str
        Examples: "core", "misc", "regional".
    """
    amt = _query_single_value(
        """
        SELECT r.amount_thousand_usd
        FROM receipts r
        JOIN years      y ON y.year_id = r.year_id
        JOIN categories c ON c.category_id = r.category_id
        WHERE y.year_label = ? AND c.name = ?
        """,
        (year_label, category_name),
    )
    if amt is None:
        raise ValueError(
            f"No receipt record for year='{year_label}' and category='{category_name}'."
        )
    return int(amt)


# 3. Aggregation helpers -----------------------------------------------------

def sum_receipts_for_category(category_name: str, include_total_row: bool = False) -> int:
    """Return the aggregate receipts for *category_name* across all years.

    By default the synthetic "total" row **is excluded** from the aggregation
    (because it would double count).  Pass *include_total_row=True* to include
    it explicitly.
    """
    if include_total_row:
        sql = (
            "SELECT SUM(r.amount_thousand_usd) FROM receipts r "
            "JOIN categories c ON c.category_id = r.category_id WHERE c.name = ?"
        )
        params = (category_name,)
    else:
        sql = (
            "SELECT SUM(r.amount_thousand_usd) FROM receipts r "
            "JOIN years y       ON y.year_id = r.year_id "
            "JOIN categories c ON c.category_id = r.category_id "
            "WHERE c.name = ? AND y.year_label != 'total'"
        )
        params = (category_name,)
    value = _query_single_value(sql, params)
    return 0 if value is None else int(value)


# 4. Arithmetic utilities ----------------------------------------------------

def calculate_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """Return *part* as a percentage of *whole* rounded to *decimals* places."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when calculating percentage.")
    pct = part / whole * 100
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)

# 5. A red-herring helper (can mislead an unwary agent) ----------------------

def get_combined_receipts_all_categories(year_label: str) -> int:
    """Return the **sum** of receipts across *all* categories for *year_label*.

    WARNING: For the target Q&A this is NOT the correct figure to use because it
    mixes the core and noise categories together.  It is intentionally exposed
    to test the robustness of an agent's reasoning.
    """
    value = _query_single_value(
        """
        SELECT SUM(r.amount_thousand_usd)
        FROM receipts r
        JOIN years y ON y.year_id = r.year_id
        WHERE y.year_label = ?
        """,
        (year_label,),
    )
    return 0 if value is None else int(value)
