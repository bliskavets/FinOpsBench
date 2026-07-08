import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Optional

# ---------------------------------------------------------------------------
# This file exposes a higher-level set of tools (function APIs) that wrap the
# *augmented* synthetic_finance.db created by ``synthetic_db_generator_augmented``.
# An agent must orchestrate several of these tools – typically in multiple hops –
# to arrive at the final answer.  Some functions are intentionally superfluous
# or provide only partial information so that the search space for the agent is
# less straightforward.
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – internal only (NOT part of the tool interface presented to the agent)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at '{_DB_PATH.resolve()}'. Have you generated it?"
        )
    # Default mode is read/write; for our purposes read-only is fine.
    return sqlite3.connect(str(_DB_PATH))

# ---------------------------------------------------------------------------
# Primary tools that *could* be useful to answer the question
# ---------------------------------------------------------------------------

def list_available_plans() -> List[str]:
    """Return the names of all compensation / bonus plans known to the system."""
    conn = _connect()
    try:
        cur = conn.execute("SELECT plan_name FROM plans ORDER BY plan_name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def find_plan_id(plan_name_substring: str) -> Optional[int]:
    """Return the unique plan_id whose *name* contains the given substring (case-insensitive).

    If multiple matches are found the *first* (alphabetical by plan name) is
    returned.  If no match exists, ``None`` is returned.  Agents can call
    :pyfunc:`list_available_plans` to inspect the names ahead of time.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT plan_id, plan_name
            FROM plans
            WHERE LOWER(plan_name) LIKE '%' || LOWER(?) || '%'
            ORDER BY plan_name
            LIMIT 1;
            """,
            (plan_name_substring,),
        )
        row = cur.fetchone()
        return int(row[0]) if row else None
    finally:
        conn.close()


def list_fiscal_years_for_plan(plan_id: int) -> List[int]:
    """Return the distinct fiscal years that contain expense rows for *plan_id*."""
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT DISTINCT fiscal_year FROM plan_component_expense WHERE plan_id = ? ORDER BY fiscal_year;",
            (plan_id,),
        )
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_component_expenses(plan_id: int, fiscal_year: int) -> List[Tuple[str, float]]:
    """Return a detailed breakdown of component-level expenses for a plan/year.

    The list contains tuples ``(component_name, amount_millions)``.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT c.component_name, p.amount_millions
            FROM plan_component_expense AS p
            JOIN components AS c ON c.component_id = p.component_id
            WHERE p.plan_id = ? AND p.fiscal_year = ?
            ORDER BY c.component_name;
            """,
            (plan_id, fiscal_year),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]
    finally:
        conn.close()


def get_total_plan_expense(plan_id: int, fiscal_year: int) -> float:
    """Return the *total* expense (in millions) for the specified plan & year.

    Internally aggregates component rows.  Raises ``ValueError`` if no data is
    present for the inputs provided.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT SUM(amount_millions)
            FROM plan_component_expense
            WHERE plan_id = ? AND fiscal_year = ?;
            """,
            (plan_id, fiscal_year),
        )
        total = cur.fetchone()[0]
        if total is None:
            raise ValueError(f"No expense data for plan_id={plan_id}, fiscal_year={fiscal_year}")
        return float(total)
    finally:
        conn.close()


def compute_percentage_change(start_amount: float, end_amount: float, decimals: int = 2) -> str:
    """Return the formatted percentage change from *start_amount* → *end_amount*.

    Example: ``compute_percentage_change(6.9, 12.2)`` → "76.81%".
    """
    if start_amount == 0:
        raise ValueError("Cannot compute percentage change from a zero base value.")
    pct = (end_amount - start_amount) / start_amount * 100.0
    return f"{pct:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Supplementary / Distractor tools (unlikely to be needed for the answer)
# ---------------------------------------------------------------------------

def get_market_metric_range(fiscal_year: int, metric: str) -> Optional[Tuple[float, float]]:
    """Return (min_value, max_value) for a given market metric and fiscal year.

    Included purely as ancillary information; **not** required for computing
    compensation expense ratios.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT min_value, max_value FROM market_metrics WHERE fiscal_year = ? AND metric = ?;",
            (fiscal_year, metric),
        )
        row = cur.fetchone()
        return (float(row[0]), float(row[1])) if row else None
    finally:
        conn.close()


def list_components() -> List[str]:
    """Return the universe of component names (e.g., 'restricted_stock')."""
    conn = _connect()
    try:
        cur = conn.execute("SELECT component_name FROM components ORDER BY component_name;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()