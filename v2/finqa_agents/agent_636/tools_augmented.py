"""tools_augmented.py
An extended set of helper functions ("tools") that allow an agent to
query the augmented synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The philosophy for this file is:
    •  Provide *human-readable*, narrowly-scoped helpers that each expose a
       single piece of information.
    •  Avoid exposing raw SQL or the underlying schema directly.  The agent
       must compose several of these tools – often in more than one hop – to
       arrive at the final answer.

Every public function includes an example usage in the docstring so an LLM can
infer the expected input / output format.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Sequence

DB_PATH = "synthetic_finance.db"  # default path used by the DB generators


# ---------------------------------------------------------------------------
#  Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a *private* SQLite connection to the synthetic DB."""
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
#  Public tools – the functions below are intended to be used by the agent.
# ---------------------------------------------------------------------------


def list_all_obligation_names() -> List[str]:
    """Return a list of *all* obligation names sorted alphabetically.

    Example:
        >>> list_all_obligation_names()[:3]
        ['capital purchase obligations', 'contingent milestone payments',
         'cross-currency swap agreements']
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT name FROM obligations ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def find_obligation_ids_by_name(fragment: str) -> List[int]:
    """Locate obligation rows whose *name* contains the given *fragment*.

    The search is case-insensitive.  Multiple matches are allowed – every
    matching obligation_id is returned.

    Example:
        >>> find_obligation_ids_by_name('debt')
        [5]
    """
    pattern = f"%{fragment.lower()}%"
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT obligation_id
              FROM obligations
             WHERE LOWER(name) LIKE ?
             ORDER BY obligation_id ASC;
            """,
            (pattern,),
        )
        return [row[0] for row in cur.fetchall()]


def get_obligation_name(obligation_id: int) -> Optional[str]:
    """Given an *obligation_id*, return its human-readable name.

    Example:
        >>> get_obligation_name(1)
        'operating lease obligations'
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT name FROM obligations WHERE obligation_id = ?;",
            (obligation_id,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def get_category_of_obligation(obligation_id: int) -> Optional[str]:
    """Return the *category* (e.g. 'debt', 'tax', 'lease') for a given row."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT c.name
              FROM categories c
              JOIN obligations o ON o.category_id = c.category_id
             WHERE o.obligation_id = ?;
            """,
            (obligation_id,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def list_obligations_in_category(category_name: str) -> List[int]:
    """Return *all* obligation_ids that belong to a certain *category*.

    Example:
        >>> list_obligations_in_category('debt')
        [5]
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT o.obligation_id
              FROM obligations o
              JOIN categories  c ON o.category_id = c.category_id
             WHERE LOWER(c.name) = LOWER(?)
             ORDER BY o.obligation_id ASC;
            """,
            (category_name,),
        )
        return [row[0] for row in cur.fetchall()]


def list_period_labels() -> List[str]:
    """Return the canonical list of period labels stored for each obligation."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT DISTINCT period_label FROM amounts_by_period ORDER BY amount_id ASC;")
        return [row[0] for row in cur.fetchall()]


def get_amount_for_period(obligation_id: int, period_label: str) -> Optional[float]:
    """Return the *amount* associated with `period_label` for the given row.

    Example:
        >>> get_amount_for_period(5, 'btw_3_5y')
        8489.0
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount
              FROM amounts_by_period
             WHERE obligation_id = ? AND period_label = ?;
            """,
            (obligation_id, period_label),
        )
        row = cur.fetchone()
    return row[0] if row else None


def get_total_amount_for_obligation(obligation_id: int) -> Optional[float]:
    """Return the *total* contractual amount for a single obligation.

    This function is intentionally implemented as a *wrapper* around
    `get_amount_for_period` to force an extra reasoning hop instead of reading
    directly from the convenience SQL view.
    """
    return get_amount_for_period(obligation_id, "total")


def get_all_obligation_ids() -> List[int]:
    """Return a list of *all* obligation_ids (unordered)."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT obligation_id FROM obligations;")
        return [row[0] for row in cur.fetchall()]


def compute_sum_of_totals(obligation_ids: Sequence[int]) -> float:
    """Compute the arithmetic sum of *total* amounts for the supplied rows.

    The helper purposely abstracts the summation so an agent can avoid manual
    loops in the reasoning chain.
    """
    if not obligation_ids:
        return 0.0

    placeholder = ",".join(["?"] * len(obligation_ids))
    query = f"""
        SELECT SUM(amount)
          FROM amounts_by_period
         WHERE period_label = 'total' AND obligation_id IN ({placeholder});
    """
    with _get_connection() as conn:
        cur = conn.execute(query, tuple(obligation_ids))
        return cur.fetchone()[0] or 0.0


def get_aggregate_total_contractual_obligations() -> float:
    """Return the grand *aggregate* line (row named 'total').

    If such a row does *not* exist, fall back to summing every individual
    obligation row.
    """
    # First: attempt to read the dedicated "total" row (fast path).
    candidate_ids = find_obligation_ids_by_name("total")
    if candidate_ids:
        total_row_id = candidate_ids[0]
        value = get_total_amount_for_obligation(total_row_id)
        if value is not None:
            return value

    # Fallback: explicit aggregation across all rows.
    return compute_sum_of_totals(get_all_obligation_ids())
