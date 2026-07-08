"""tools_augmented.py
--------------------------------------------------------------------------
Higher-level *domain* helpers that wrap the augmented SQLite database
(`synthetic_finance.db`).  No ad-hoc SQL is exposed; instead each function
encapsulates a narrowly-scoped query so that an agent must chain several of
those tools to reconstruct the final answer.

Design choice – multi-hop retrieval
===================================
Obtaining the figure required for the target question now takes **two** hops
per numeric fact:

1.  Resolve the *internal* `line_items.id` that corresponds to a public code
    such as "RL_END" (repurchase liability ending balance) or "RL_RECLASS"
    (reclassification to litigation reserve).
2.  Use that `id` together with a fiscal year to fetch the amount from
    `yearly_amounts`.

Extra helper utilities (listing all available codes, fetching a description)
are provided to enlarge the action space; they are **not** strictly
necessary for the optimal plan and may act as distractors.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _require_db(db_path: Path) -> None:
    if not db_path.exists():
        raise RuntimeError(
            f"Expected database not found at {db_path}. "
            "Have you executed synthetic_db_generator_augmented.py?"
        )


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_available_line_item_codes(db_path: Optional[Path] = None) -> List[str]:
    """Return a list of all *codes* present in the `line_items` dictionary."""
    db_path = db_path or _DB_PATH
    _require_db(db_path)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM line_items ORDER BY code;")
        return [row[0] for row in cur.fetchall()]


def get_line_item_id(code: str, db_path: Optional[Path] = None) -> int:
    """Given a public *code* (e.g. "RL_END"), return the internal numeric ID.

    Raises
    ------
    RuntimeError
        If the supplied code does not exist in the dictionary.
    """
    db_path = db_path or _DB_PATH
    _require_db(db_path)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM line_items WHERE code = ?;", (code,))
        row = cur.fetchone()

    if row is None:
        raise RuntimeError(f"Unknown line-item code '{code}'.")

    return int(row[0])


def get_line_item_description(code: str, db_path: Optional[Path] = None) -> str:
    """Return the human-readable description for a given line-item *code*."""
    db_path = db_path or _DB_PATH
    _require_db(db_path)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT description FROM line_items WHERE code = ?;", (code,))
        row = cur.fetchone()

    if row is None:
        raise RuntimeError(f"Unknown line-item code '{code}'.")

    return str(row[0])


def get_amount_by_year_and_id(year: int, line_item_id: int, *, db_path: Optional[Path] = None) -> int:
    """Return the *amount (in millions)* for a given fiscal `year` and
    `line_item_id`.

    Parameters
    ----------
    year : int
        Fiscal year being queried (e.g. 2013).
    line_item_id : int
        Primary-key value from the `line_items` table.
    db_path : pathlib.Path, optional
        Custom location of the SQLite DB; defaults to *synthetic_finance.db*.
    """
    db_path = db_path or _DB_PATH
    _require_db(db_path)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_mm
              FROM yearly_amounts
             WHERE year = ? AND line_item_id = ?;
            """,
            (year, line_item_id),
        )
        row = cur.fetchone()

    if row is None:
        raise RuntimeError(
            f"No amount found for year={year}, line_item_id={line_item_id}."
        )

    return int(row[0])


def get_amount_by_year_and_code(year: int, code: str, *, db_path: Optional[Path] = None) -> int:
    """Convenience wrapper that combines `get_line_item_id` and
    `get_amount_by_year_and_id`.  This single call returns the requested amount
    but still performs **two** internal queries, preserving the multi-hop nature
    for an agent that may choose to call the lower-level tools directly.  An
    agent *could* rely on this tool alone, but there is no guarantee it will
    discover it among the larger list of available helpers.
    """
    line_item_id = get_line_item_id(code, db_path=db_path)
    return get_amount_by_year_and_id(year, line_item_id, db_path=db_path)


def compute_adjusted_ending_balance(year: int = 2013, *, db_path: Optional[Path] = None) -> int:
    """Domain-specific shortcut that directly implements the accounting formula:

            adjusted = RL_END – RL_RECLASS

    Although this helper yields the final answer in one step, it delegates the
    retrieval of *each* component to the multi-hop tools above.  It is included
    to demonstrate that the critical path is still recoverable programmatically
    for evaluation purposes.
    """
    rl_end = get_amount_by_year_and_code(year, "RL_END", db_path=db_path)
    rl_reclass = get_amount_by_year_and_code(year, "RL_RECLASS", db_path=db_path)
    return rl_end - rl_reclass
