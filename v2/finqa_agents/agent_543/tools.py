import os
import sqlite3
from typing import List, Union

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# The DB path is provided through an env-var so that the same code works for
# both the generation and the evaluation environments.
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers – *not* exposed as tools
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Union[float, None]:
    """Run a SQL query that is expected to return exactly **one** cell.

    The helper opens a short-lived SQLite connection, executes the query and
    returns the first column of the first row (or *None* if no rows match).
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Public tool abstractions
# ---------------------------------------------------------------------------

def list_investment_groups() -> List[str]:
    """List all *investment groups* present in the dataset.

    Mainly useful for discovery and debugging; it is **not required** to solve
    the target question but can help an agent explore the database schema.
    """
    query = "SELECT DISTINCT group_name FROM cumulative_returns ORDER BY group_name;"
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query)
    groups = [row[0] for row in cur.fetchall()]
    conn.close()
    return groups


def get_cumulative_return(group_name: str, year: int) -> float:
    """Return the *cumulative* total-return index for the given group & year.

    The values are expressed on a base-100 scale where 2011 equals 100.
    For example: ``get_cumulative_return("s&p 500", 2012) -> 105.45``
    """
    value = _fetch_single_value(
        "SELECT cumulative_return FROM cumulative_returns WHERE group_name = ? AND year = ?;",
        (group_name, year),
    )
    if value is None:
        raise ValueError(f"No data for group '{group_name}' in year {year}")
    return float(value)


def convert_cumulative_to_total_return(cumulative_value: float) -> float:
    """Convert a *cumulative* index value to the **total return** percentage.

    Because the base year (2011) equals 100, the percentage gain is simply
    ``cumulative_value – 100``.
    """
    return round(cumulative_value - 100.0, 2)


def pretty_format_number(value: float) -> str:
    """Nicely format a float by stripping trailing zeros & any dangling dot.

    Example conversions:
        5.40 -> "5.4"
        5.00 -> "5"
    """
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text