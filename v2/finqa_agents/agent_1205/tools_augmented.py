import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"

# -------------------------------------------------------------
# Low-level helpers (NOT visible to the agent – keep private)
# -------------------------------------------------------------

def _connect():
    """Return a new SQLite connection to the synthetic DB."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: tuple):
    conn = _connect()
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows.")
        return row[0]
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = _connect()
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# -------------------------------------------------------------
# Public tools (visible to the agent)
# -------------------------------------------------------------

# 1. Dimension-lookup helpers – force an agent to perform ID look-ups first

def get_year_id(fiscal_year: int) -> int:
    """Return the internal database identifier for a given fiscal year."""
    q = "SELECT id FROM reporting_years WHERE fiscal_year = ?"
    return _fetch_one(q, (fiscal_year,))


def get_category_id(category_name: str) -> int:
    """Return the internal category identifier matching the given name (case-insensitive)."""
    q = "SELECT id FROM hedge_categories WHERE LOWER(name) = LOWER(?)"
    return _fetch_one(q, (category_name,))

# 2. Core fact lookup – requires both IDs obtained above

def get_hedge_value_millions(year_id: int, category_id: int) -> float:
    """Return the hedge value (in millions) for the specified year & category IDs."""
    q = """
        SELECT value_millions
        FROM hedge_values
        WHERE year_id = ? AND category_id = ?
    """
    return _fetch_one(q, (year_id, category_id))

# 3. Utility maths tools – help compose the final answer in steps

def sum_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers."""
    return sum(numbers)


def percentage(part: float, whole: float, absolute: bool = True) -> float:
    """Compute what percentage *part* represents of *whole*.

    If ``absolute`` is True (default) the absolute values of both inputs are
    used – handy for gains / losses that may be negative.
    """
    if absolute:
        part = abs(part)
        whole = abs(whole)
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage: denominator is zero.")
    return (part / whole) * 100

# -------------------------------------------------------------
# Extra (mostly irrelevant) tools – potential distractions
# -------------------------------------------------------------

def list_categories_by_portfolio_group(group: str) -> List[str]:
    """Return the list of hedge category names that belong to a given portfolio group (credit/market/operational)."""
    rows = _fetch_all(
        "SELECT name FROM hedge_categories WHERE LOWER(portfolio_group) = LOWER(?)",
        (group,),
    )
    return [r[0] for r in rows]


def get_total_counterparty_exposure() -> float:
    """Return aggregate exposure across all counterparties (pure distraction)."""
    q = "SELECT SUM(exposure_millions) FROM counterparty"
    return _fetch_one(q, tuple())


def get_random_hedge_adjustment(value_id: int) -> float:
    """Return the accounting adjustment applied to a specific hedge value ID (irrelevant for the target calculation)."""
    q = "SELECT adjustment FROM hedge_adjustments WHERE value_id = ? LIMIT 1"
    return _fetch_one(q, (value_id,))