import os
import sqlite3
from typing import List, Dict, Tuple, Any

"""
Augmented TOOLKIT (Step 6)
=========================
All helper functions defined here are *tools* the language-agent can call.
They sit on top of the augmented SQLite database produced by
`synthetic_db_generator_augmented.py` and never expose raw SQL to the agent.
Each tool has a descriptive name and a docstring that can be shown to the
agent.

Design goals
------------
1. Force the agent to navigate *at least* two hops before it can answer the
   question.
2. Provide some tempting-but-irrelevant distractions.
3. Keep the path to the correct answer deterministic and testable.

High-level path to the answer
----------------------------
 • Step 1  – Locate the acquisition IDs that match the two deals (one fixed-income,
             one liquidity-products) using *keyword search*.
 • Step 2  – Fetch the associated inflow amount for each acquisition ID.
 • Step 3  – Compare the two numbers.

The agent therefore needs a minimum of 3 tool invocations per side (search →
select ID → fetch amount) plus a comparison, yielding a multi-hop trajectory.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found — ensure the DB generator has been run."
        )
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# TOOL 1 ─ search_acquisitions
# ---------------------------------------------------------------------------

def search_acquisitions(keyword: str) -> List[int]:
    """Return a list of acquisition IDs whose *description*, *counterparty* or
    *acquisition label* contains the given **keyword** (case-insensitive).

    Example usage:
        ids = search_acquisitions("stable value")
    """
    kw_like = f"%{keyword.lower()}%"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
            FROM acquisitions
            WHERE LOWER(description)    LIKE ?
               OR LOWER(counterparty)   LIKE ?
               OR LOWER(acquisition)    LIKE ?;
            """,
            (kw_like, kw_like, kw_like),
        )
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# TOOL 2 ─ filter_by_year_and_class
# ---------------------------------------------------------------------------

def filter_by_year_and_class(acquisition_ids: List[int], year: int, asset_class: str) -> List[int]:
    """Given a list of *acquisition_ids*, keep only those that match the provided
    **year** *and* **asset_class** (case-insensitive). The returned list keeps the
    original ordering.
    """
    if not acquisition_ids:
        return []
    placeholders = ",".join("?" for _ in acquisition_ids)
    params: Tuple[Any, ...] = tuple(acquisition_ids) + (year, asset_class.lower())
    query = f"""
        SELECT a.id
        FROM acquisitions a
        JOIN asset_classes c ON a.asset_class_id = c.id
        WHERE a.id IN ({placeholders})
          AND a.year = ?
          AND LOWER(c.name) = ?
        ORDER BY a.id;
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# TOOL 3 ─ get_inflow_amount_for_acquisition
# ---------------------------------------------------------------------------

def get_inflow_amount_for_acquisition(acquisition_id: int) -> float:
    """Return the *total inflow* (sum of positive amounts) in billions of USD for
    the specified **acquisition_id**.  Outflows, if any, are ignored.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_billion)
            FROM flows
            WHERE acquisition_id = ?
              AND flow_dir = 'inflow';
            """,
            (acquisition_id,),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"No inflow data for acquisition_id {acquisition_id}")
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 4 ─ compare_numbers
# ---------------------------------------------------------------------------

def compare_numbers(a: float, b: float, operator: str = ">") -> bool:
    """Generic numerical comparator.

    Supported **operator** values: ">", "<", ">=", "<=", "==", "!=".
    Returns a boolean.
    """
    if operator == ">":
        return a > b
    if operator == "<":
        return a < b
    if operator == ">=":
        return a >= b
    if operator == "<=":
        return a <= b
    if operator == "==":
        return a == b
    if operator == "!=":
        return a != b
    raise ValueError(f"Unsupported operator '{operator}'")


# ---------------------------------------------------------------------------
# TOOL 5 ─ sum_values (useful but not required)
# ---------------------------------------------------------------------------

def sum_values(values: List[float]) -> float:
    """Return the arithmetic sum of the provided list of numbers."""
    return float(sum(values))


# ---------------------------------------------------------------------------
# Some *distraction* tools (still valid, but not needed for the answer)
# ---------------------------------------------------------------------------

def list_asset_classes() -> List[str]:
    """Return all asset-class names present in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM asset_classes ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_outflow_total_for_year(asset_class: str, year: int) -> float:
    """Return cumulative *outflows* (negative numbers expressed as positive
    magnitudes) for a given asset-class and year.  Irrelevant for the current
    question but offered as a potential trap."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(ABS(f.amount_billion))
            FROM flows f
            JOIN acquisitions a ON f.acquisition_id = a.id
            JOIN asset_classes c ON a.asset_class_id = c.id
            WHERE f.flow_dir = 'outflow'
              AND a.year = ?
              AND LOWER(c.name) = ?;
            """,
            (year, asset_class.lower()),
        )
        row = cur.fetchone()
        return float(row[0] or 0.0)

# ---------------------------------------------------------------------------
# End of tools_augmented.py
# ---------------------------------------------------------------------------
