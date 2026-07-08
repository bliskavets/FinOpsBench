import sqlite3
from typing import List, Tuple, Dict, Union

"""
-------------------------------------------------------------------------------
Augmented Tools Layer
-------------------------------------------------------------------------------
These helper functions provide an **abstraction layer** on top of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.  Only these
Python call-level abstractions are meant to be exposed to the language-model
agent.  They purposefully hide SQL details and encourage multi-step reasoning.
-------------------------------------------------------------------------------
Design notes
------------
1.  The agent first needs to discover which *property categories* exist.
2.  It then has to discover which *metrics* are tracked for a category and for
    which *years*.
3.  To obtain a specific value it must supply: (category, year, metric_name).
4.  Numerical helper utilities (e.g., `compute_ratio`) are **decoupled** from
    the data-access tools so that at least two tool calls are required in order
    to reach the final answer.
5.  Several *distractor* tools are provided (e.g., growth rate computation) to
    increase the branching factor of the search space.
-------------------------------------------------------------------------------
"""

DB_PATH = "synthetic_finance.db"  # default path used by the generator

# -----------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# -----------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility to run a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Union[Tuple, None]:
    """Fetch a single row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return row

# -----------------------------------------------------------------------------
# Publicly exposed TOOLS (callables for the agent)
# -----------------------------------------------------------------------------

def list_property_categories() -> List[str]:
    """
    Return all property categories available in the database (sorted A-Z).
    Useful as a discovery step.
    """
    rows = _fetchall("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_metric_names(category_name: str) -> List[str]:
    """
    List all metric names tracked for a given category (case-insensitive).
    E.g., "size_sqft", "approximate_number".
    """
    rows = _fetchall(
        """
        SELECT DISTINCT metric_name
        FROM metrics
        JOIN categories ON categories.id = metrics.category_id
        WHERE LOWER(categories.name) = LOWER(?)
        ORDER BY metric_name;
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def list_available_years(category_name: str, metric_name: str) -> List[int]:
    """
    Return a sorted list of years for which a particular metric is available
    for the specified category.
    """
    rows = _fetchall(
        """
        SELECT DISTINCT year
        FROM metrics
        JOIN categories ON categories.id = metrics.category_id
        WHERE LOWER(categories.name) = LOWER(?)
          AND LOWER(metric_name) = LOWER(?)
        ORDER BY year ASC;
        """,
        (category_name, metric_name),
    )
    return [r[0] for r in rows]


def get_metric_value(category_name: str, year: int, metric_name: str) -> float:
    """
    Retrieve the numeric value of *metric_name* for *category_name* in *year*.

    If no such record exists, raises a ValueError.
    """
    row = _fetchone(
        """
        SELECT metric_value
        FROM metrics
        JOIN categories ON categories.id = metrics.category_id
        WHERE LOWER(categories.name) = LOWER(?)
          AND year = ?
          AND LOWER(metric_name) = LOWER(?)
        LIMIT 1;
        """,
        (category_name, year, metric_name),
    )
    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' for category '{category_name}' in year {year} not found."
        )
    return float(row[0])


def get_latest_metric_value(category_name: str, metric_name: str) -> Dict[str, float]:
    """
    Convenience helper that returns the **most recent** (year, value) pair for a
    given metric & category.  The agent may decide whether to rely on this or
    query an explicit year.
    """
    row = _fetchone(
        """
        SELECT year, metric_value
        FROM metrics
        JOIN categories ON categories.id = metrics.category_id
        WHERE LOWER(categories.name) = LOWER(?)
          AND LOWER(metric_name) = LOWER(?)
        ORDER BY year DESC
        LIMIT 1;
        """,
        (category_name, metric_name),
    )
    if row is None:
        raise ValueError(
            f"No metric '{metric_name}' available for category '{category_name}'."
        )
    return {"year": int(row[0]), "value": float(row[1])}

# -----------------------------------------------------------------------------
# Numerical helper utilities  (data-agnostic)
# -----------------------------------------------------------------------------

def compute_ratio(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator* rounded to two decimals."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing ratio.")
    return round(numerator / denominator, 2)


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """
    Compute percentage change from *old_value* to *new_value* (useful distractor).
    Returns a value like 12.34 meaning 12.34%.
    """
    if old_value == 0:
        raise ValueError("Old value cannot be zero when computing percentage change.")
    return round((new_value - old_value) / old_value * 100, 2)

