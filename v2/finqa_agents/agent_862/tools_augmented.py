"""tools_augmented.py
A richer collection of abstraction layers ("tools") that sit on top of the
augmented synthetic finance database.  Each function is deliberately narrow
in scope so that an agent has to combine several of them (multi-hop
reasoning) to ultimately answer the question.

Every public function declared below is considered a *tool* available to the
LLM agent.  None of them exposes raw SQL – they are all self-contained and
safe.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent) --------------------------------
# ---------------------------------------------------------------------------

_DB_FILENAME = "synthetic_finance.db"


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite database.

    Using the URI flag ``immutable=1`` guarantees that the database cannot be
    modified from within the Python process (extra safety for the shared
    evaluation environment).
    """

    db_path = Path(db_path or _DB_FILENAME)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database was not found at {db_path.resolve()}. Did you run the generator?"
        )

    return sqlite3.connect(f"file:{db_path}?immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Public tools (available to the agent) --------------------------------------
# ---------------------------------------------------------------------------

# 1. Discoverability helpers -------------------------------------------------

def list_share_type_names() -> List[str]:
    """Return *all* share-type names present in the database (ascending order).

    Example output::
        ["incentive_performance_unit", "restricted_stock_unit", "stock_option"]
    """

    conn = _get_connection()
    try:
        cur = conn.execute("SELECT name FROM share_types ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_share_type_id_by_name(share_type_name: str) -> int:
    """Return the *numeric identifier* corresponding to ``share_type_name``.

    Raises ``ValueError`` if the supplied name does not exist in the DB."""

    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT id FROM share_types WHERE name = ?;", (share_type_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown share type name: {share_type_name!r}")
        return row[0]
    finally:
        conn.close()


# 2. Year-end balances -------------------------------------------------------

def get_year_end_nonvested_shares_by_id(share_type_id: int, fiscal_year: int) -> int:
    """Return the number of *non-vested* shares outstanding (in thousands)
    for the specified ``share_type_id`` at *fiscal-year end*.

    Raises ``ValueError`` if the record is missing.
    """

    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT shares_thousands
            FROM nonvested_shares_balance
            WHERE share_type_id = ? AND fiscal_year = ?;
            """,
            (share_type_id, fiscal_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No year-end balance for share_type_id={share_type_id} and year={fiscal_year}."
            )
        return row[0]
    finally:
        conn.close()


# 3. In-year movements -------------------------------------------------------

def get_in_year_nonvested_share_movements_by_id(
    share_type_id: int, fiscal_year: int
) -> List[Tuple[str, int]]:
    """Return the list of *movements* (grants, vestings, forfeitures, …)
    that occurred for ``share_type_id`` during ``fiscal_year``.

    Each element is a tuple ``(movement_type, amount_thousands)``.  The order
    of the returned list is the insertion order recorded in the DB.
    """

    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT movement_type, amount_thousands
            FROM nonvested_share_movements
            WHERE share_type_id = ? AND fiscal_year = ?;
            """,
            (share_type_id, fiscal_year),
        )
        return [(row[0], row[1]) for row in cur.fetchall()]
    finally:
        conn.close()


# 4. Noise / distraction tools ----------------------------------------------

def get_total_option_intrinsic_value(year: int) -> int:
    """Return the *total intrinsic value* (in USD millions) of options exercised
    in the supplied ``year``.

    This information is **unrelated** to the target question but emulates real
    analyst environments where an LLM must pick the right signal from the
    noise.
    """

    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT intrinsic_value_mil FROM option_intrinsic_values WHERE fiscal_year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No intrinsic value recorded for options exercised in year {year}."
            )
        return row[0]
    finally:
        conn.close()


def get_cash_received_from_option_exercises(year: int) -> int:
    """Return the amount of *cash received* (in USD millions) from option
    exercises in ``year``.  Another intentionally irrelevant tool."""

    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT cash_mil FROM option_exercise_cash WHERE fiscal_year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No cash-received data for year {year}.")
        return row[0]
    finally:
        conn.close()


# Convenience: module export list so evaluation harnesses can pick tools ----
__all__ = [
    # Discovery
    "list_share_type_names",
    "get_share_type_id_by_name",
    # Core data retrieval
    "get_year_end_nonvested_shares_by_id",
    "get_in_year_nonvested_share_movements_by_id",
    # Noise
    "get_total_option_intrinsic_value",
    "get_cash_received_from_option_exercises",
]
