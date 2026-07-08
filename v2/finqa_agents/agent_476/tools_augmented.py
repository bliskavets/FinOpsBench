import os
import sqlite3
from typing import List, Optional, Tuple

"""
Tools – Augmented Edition
=========================
These helper functions form the **only** interface an agent is allowed to use in
order to retrieve information from the *augmented* synthetic_finance.db created
by `synthetic_db_generator_augmented.py`.

The database schema (for reference only – *do not* expose raw SQL to agents):

    lease_categories(category_id INTEGER PK, name TEXT UNIQUE)
    periods(period_id INTEGER PK, label TEXT UNIQUE, is_aggregate INTEGER, sort_order INTEGER)
    lease_payments(payment_id INTEGER PK,
                  period_id INTEGER  FK → periods(period_id),
                  category_id INTEGER FK → lease_categories(category_id),
                  amount_thousands INTEGER)

All monetary amounts are stored **in thousands** exactly as they appear in the
footnote disclosure.

Design Goals for the Tool Layer
-------------------------------
1. *Abstraction*: No direct SQL.  Each function performs a single, well-defined
   retrieval task.
2. *Multi-hop Reasoning*:  Purposefully split the retrieval of a number into two
   steps (period → id, id → amount) so that an agent must compose calls.
3. *Distractors*:  Expose extra helpers that look useful but are unrelated to
   the specific question, increasing the search space for an agent.
"""

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal low-level helper (NOT exported to agents)
# ---------------------------------------------------------------------------

def _query(sql: str, params: Tuple = ()) -> List[Tuple]:
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH}'. Did you run synthetic_db_generator_augmented.py?"
        )
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ===========================================================================
# Public tool functions
# ===========================================================================

def list_lease_categories() -> List[str]:
    """Return all lease category names available in the database."""
    rows = _query("SELECT name FROM lease_categories ORDER BY category_id;")
    return [r[0] for r in rows]


def get_period_id(label: str) -> int:
    """Return the numeric `period_id` that corresponds to a human-readable label.

    Example:
        period_id = get_period_id("2012")
    """
    rows = _query("SELECT period_id FROM periods WHERE label = ?;", (label,))
    if not rows:
        raise ValueError(f"Unknown period label: '{label}'.")
    return rows[0][0]


def list_period_labels(include_aggregates: bool = True) -> List[str]:
    """Return all period labels.

    Args:
        include_aggregates: If False, only non-aggregate periods (is_aggregate=0)
                            are returned.
    """
    if include_aggregates:
        rows = _query("SELECT label FROM periods ORDER BY sort_order;")
    else:
        rows = _query("SELECT label FROM periods WHERE is_aggregate = 0 ORDER BY sort_order;")
    return [r[0] for r in rows]


def list_aggregate_periods() -> List[str]:
    """Return the labels of *aggregate* (summary) period rows only."""
    rows = _query("SELECT label FROM periods WHERE is_aggregate = 1 ORDER BY sort_order;")
    return [r[0] for r in rows]


def get_amount_thousands(period_id: int, category_name: str) -> int:
    """Return the lease-payment amount (in thousands) for a given period *id* and category.

    This function forces the caller to know (or discover) the period_id first,
    thereby ensuring at least a two-step workflow for information extraction.
    """
    rows = _query(
        """
        SELECT lp.amount_thousands
          FROM lease_payments lp
          JOIN lease_categories lc USING (category_id)
         WHERE lp.period_id = ? AND lc.name = ?;""",
        (period_id, category_name),
    )
    if not rows:
        raise ValueError(
            f"No payment found for period_id={period_id}, category='{category_name}'."
        )
    return rows[0][0]


# ---------------------------------------------------------------------------
# Additional *distractor* helpers (not needed for the correct answer but they
# look tempting to an uninformed agent).  They serve to increase environment
# complexity without blocking the optimal solution.
# ---------------------------------------------------------------------------

def get_random_period_sample(n: int = 3) -> List[str]:
    """Return *n* random period labels. (Potential red-herring helper)"""
    rows = _query(
        "SELECT label FROM periods ORDER BY RANDOM() LIMIT ?;",
        (n,),
    )
    return [r[0] for r in rows]


def get_total_by_category(category_name: str) -> Optional[int]:
    """Convenience wrapper that *might* return a useful aggregate but is ambiguous.

    It simply looks for any aggregate period whose label contains the word
    'total' AND matches the category.  For the task at hand, the agent will
    still need to verify it chose the *correct* total label.
    """
    rows = _query(
        """
        SELECT lp.amount_thousands
          FROM lease_payments lp
          JOIN periods p  ON p.period_id  = lp.period_id
          JOIN lease_categories lc ON lc.category_id = lp.category_id
         WHERE lc.name = ?
           AND p.is_aggregate = 1
           AND LOWER(p.label) LIKE '%total%'
        ORDER BY p.sort_order
        LIMIT 1;""",
        (category_name,),
    )
    return rows[0][0] if rows else None
