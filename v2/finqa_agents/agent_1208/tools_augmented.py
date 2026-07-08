import sqlite3
from pathlib import Path
from typing import List, Dict, Union

"""
Layer of abstractions sitting on top of the *augmented* SQLite database produced by
synthetic_db_generator_augmented.py.

The schema (recap)
------------------
1. categories(id INTEGER, name TEXT, parent_category TEXT)
2. category_aliases(alias TEXT, category_id INTEGER)
3. sales(year INTEGER, category_id INTEGER, metric TEXT, amount INTEGER)
4. revenue_components(year INTEGER, component TEXT, amount INTEGER)

The agent never interacts with raw SQL – it must rely on the tools below.  For
the target question (percentage contribution of the Men category to total 2006
net revenues) one viable path is:
    1. cat_id = get_category_id_from_alias("Men")
    2. men_sales = get_sales_metric(cat_id, 2006, "net_sales_thousands")
    3. comps = get_revenue_components(2006)
    4. total_revenues = comps["net_sales_thousands"] + comps["license_revenues_thousands"]
       # OR directly fetch comps["total_net_revenues_thousands"]
    5. answer = calculate_percentage(men_sales, total_revenues, 1)

Multiple hops are therefore required and there are several alternative
branches (agent may or may not perform the explicit summation step).
"""

###############################################################################
# Locate database
###############################################################################
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internals
###############################################################################

def _fetch_one(query: str, params: tuple):
    """Return a single scalar value, or raise if nothing is found."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for supplied parameters.")
        return row[0]
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Public tools exposed to the agent
###############################################################################

def get_category_id_from_alias(alias: str) -> int:
    """Return the *canonical* category id that corresponds to an arbitrary alias.

    Examples:
        get_category_id_from_alias("men")     -> 1
        get_category_id_from_alias("Men's")   -> 1
    """
    query = """
        SELECT category_id
        FROM category_aliases
        WHERE LOWER(alias) = LOWER(?)
    """
    return int(_fetch_one(query, (alias,)))


def get_category_name(category_id: int) -> str:
    """Return the canonical category *name* for a given id (helper for debugging)."""
    query = "SELECT name FROM categories WHERE id = ?"
    return str(_fetch_one(query, (category_id,)))


def list_available_metrics(category_id: int, year: int) -> List[str]:
    """Return the list of metric names stored for (*category_id*, *year*)."""
    rows = _fetch_all(
        """
        SELECT metric FROM sales
        WHERE category_id = ? AND year = ?
        """,
        (category_id, year),
    )
    return [row["metric"] for row in rows]


def get_sales_metric(category_id: int, year: int, metric: str) -> int:
    """Return the *amount* for the supplied (category_id, year, metric)."""
    query = """
        SELECT amount FROM sales
        WHERE category_id = ? AND year = ? AND metric = ?
    """
    return int(_fetch_one(query, (category_id, year, metric)))


def get_revenue_components(year: int) -> Dict[str, int]:
    """Return a dict of {component_name: amount} for a given *year*."""
    rows = _fetch_all(
        """
        SELECT component, amount
        FROM revenue_components
        WHERE year = ?
        """,
        (year,),
    )
    return {row["component"]: int(row["amount"]) for row in rows}


def get_revenue_component(year: int, component: str) -> int:
    """Return a single revenue component for *year* (convenience wrapper)."""
    query = """
        SELECT amount FROM revenue_components
        WHERE year = ? AND component = ?
    """
    return int(_fetch_one(query, (year, component)))


def sum_values(values: List[Union[int, float]]) -> Union[int, float]:
    """Return the arithmetic sum of a list of numeric values."""
    return sum(values)


def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> str:
    """Return a formatted percentage string representing *part* / *whole*.

    The format keeps *decimals* number of digits after the dot.
    Example: calculate_percentage(255681, 430689, 1) -> "59.4%"
    """
    if whole == 0:
        raise ValueError("Denominator 'whole' must be non-zero.")
    pct = round(part / whole * 100, decimals)
    fmt = f"{{:.{decimals}f}}%" if decimals > 0 else "{:.0f}%"
    return fmt.format(pct)
