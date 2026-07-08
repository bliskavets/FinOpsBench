"""tools_augmented.py

Augmented toolset that exposes *granular* access to the richer SQLite schema
built by `synthetic_db_generator_augmented.py`.  The functions are purposely
fine-grained so that an agent must chain **multiple** calls – and perform some
numerical reasoning – in order to derive the final answer.

Schema recap (for implementers, **not** revealed to the agent in the prompt):
--------------------------------------------------------------------------
    segments(id, name)
    contract_terms(segment_id, term_type, years)
    depreciation_effects(segment_id, adjustment_type, expense_change)

Key design choices
------------------
1. Instead of a single "give-me-everything" function, we expose separate
   look-ups for segment → id, id → contract term, and id → depreciation change.
   This forces a *three-hop* retrieval path even before doing any arithmetic.
2. A few utility/distraction helpers (e.g., `list_all_segments`) are provided
   to enlarge the action space and potentially mislead less careful agents.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

###############################################################################
# Low-level DB helper (hidden from the prompt but needed for the implementation)
###############################################################################

_DB_PATH = Path("synthetic_finance.db")


def _ro_conn(db_path: Optional[str | Path] = None) -> sqlite3.Connection:  # noqa: D401
    """Return a read-only SQLite connection to *db_path* (defaults to `_DB_PATH`)."""
    path = Path(db_path) if db_path is not None else _DB_PATH
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)

###############################################################################
# Core information-retrieval tools (needed for the *actual* solution)
###############################################################################


def get_segment_id(segment_name: str, *, db_path: str | Path | None = None) -> int:
    """Return the internal numeric identifier for *segment_name*.

    Parameters
    ----------
    segment_name : str
        Human-readable name of the business segment (case-insensitive).

    Returns
    -------
    int
        The primary-key `id` value from the `segments` table.
    """
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM segments WHERE lower(name) = lower(?)", (segment_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown segment: {segment_name!r}")
        (seg_id,) = row
        return int(seg_id)


def get_contract_term_years(segment_id: int, term_type: str = "standard_initial", *, db_path: str | Path | None = None) -> int:
    """Fetch the contract term length (*years*) for a given segment.

    The caller must supply the *numeric* `segment_id` first, encouraging an
    extra reasoning step.
    """
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT years
              FROM contract_terms
             WHERE segment_id = ?
               AND term_type   = ?
            """,
            (segment_id, term_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No contract term recorded for segment_id={segment_id} & term_type={term_type!r}",
            )
        (years,) = row
        return int(years)


def get_annual_depreciation_change(segment_id: int, adjustment_type: str = "increase_life_1_year", *, db_path: str | Path | None = None) -> int:
    """Return the *signed* annual change in depreciation expense (in millions).

    A negative value denotes a *decrease* in expense, positive an *increase*.
    For the final calculation the agent will typically want the absolute value.
    """
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT expense_change
              FROM depreciation_effects
             WHERE segment_id      = ?
               AND adjustment_type = ?
            """,
            (segment_id, adjustment_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No depreciation record for segment_id={segment_id} & adjustment_type={adjustment_type!r}",
            )
        (delta,) = row
        return int(delta)

###############################################################################
# Convenience helpers (may or may not be useful for the task)
###############################################################################

def list_all_segments(*, db_path: str | Path | None = None) -> List[str]:
    """Return the names of *all* business segments stored in the database."""
    with _ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM segments ORDER BY name COLLATE NOCASE")
        return [row[0] for row in cur.fetchall()]


def to_absolute(value: int) -> int:  # Simple arithmetic helper
    """Return the absolute value of *value*.

    Provided as a separate tool so that an agent might (or might not) decide to
    call it instead of performing the operation internally.
    """
    return abs(value)

###############################################################################
# Distraction / non-essential utilities (increase search space)
###############################################################################


def get_random_segment_example() -> str:  # noqa: D401 – playful helper
    """Return an arbitrary segment name (hard-coded).  *Not* needed for the answer."""
    return "Healthcare"  # chosen from segments table – unrelated to the task
