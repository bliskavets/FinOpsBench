"""tools_augmented.py

A richer toolset built on top of the *augmented* SQLite database that was
created by `synthetic_db_generator_augmented.py`.

These tools purposely expose only partial views or require several hops in
order for an agent to arrive at the final answer, while also providing a few
realistic distractors that are *not* necessary to solve the core task.
"""

from typing import List, Tuple
import sqlite3

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper functions (not intended to be called by the agent directly)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a SELECT that may return multiple rows and close the connection."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Tuple:
    """Execute a SELECT expected to yield exactly one row (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Core reserve–related tools (needed to reach the correct answer)
# ---------------------------------------------------------------------------

def list_years_with_reserve_data() -> List[int]:
    """Return the calendar years for which reserve *component* data exists."""
    rows = _fetchall("SELECT DISTINCT year FROM reserve_components ORDER BY year;")
    return [int(r[0]) for r in rows]


def get_components_for_year(year: int) -> List[Tuple[str, float]]:
    """
    Return a list of (component_code, amount) pairs for the specified year.
    Example: [("CEDING_CASE", 138.4), ("ADD_CASE", 90.6), ...]
    """
    rows = _fetchall(
        "SELECT component_code, amount FROM reserve_components WHERE year = ?;",
        (year,),
    )
    return [(str(code), float(amount)) for code, amount in rows]


def is_component_included_in_gross(component_code: str) -> bool:
    """
    Tell whether a component should be counted toward *gross* reserves according
    to the `include_in_gross` flag stored in `component_lookup`.
    """
    row = _fetchone(
        "SELECT include_in_gross FROM component_lookup WHERE component_code = ?;",
        (component_code,),
    )
    if row is None:
        raise ValueError(f"Unknown component code: {component_code}")
    return bool(row[0])


# -------------------- Convenience maths tools (multi-hop helpers) ------------

def compute_sum(values: List[float]) -> float:
    """Simply return the arithmetic sum of a list of numeric values."""
    return float(sum(values))


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """
    Compute the standard percentage change from `old_value` to `new_value`.
    A negative result indicates a decline.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Distractor / non-essential tools (realistic but NOT needed for the answer)
# ---------------------------------------------------------------------------

def get_inflation_rate(year: int) -> float:
    """Return the (synthetic) year-end inflation rate stored in the DB."""
    row = _fetchone(
        "SELECT inflation FROM economic_indicators WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No inflation data for year {year}")
    return float(row[0])


def get_gdp_value(year: int) -> float:
    """Return the (synthetic) GDP value in billions of USD for the given year."""
    row = _fetchone(
        "SELECT gdp FROM economic_indicators WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No GDP data for year {year}")
    return float(row[0])


def get_reinsurance_receivable(year: int) -> float:
    """Return the reinsurance receivable amount (usually a negative number)."""
    row = _fetchone(
        "SELECT amount FROM reinsurance_receivables WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No reinsurance receivable data for year {year}")
    return float(row[0])

# ---------------------------------------------------------------------------
# End of file
# ---------------------------------------------------------------------------