import sqlite3
from typing import List, Dict, Optional, Any

"""
Augmented tool-set for interacting with the synthetic_finance.db database that
is created by *synthetic_db_generator_augmented.py*.

The idea behind this tool-set is to oblige an agent to perform the solution in
multiple hops:
    1) obtain an overview of all dividend entries that exist for a given year;
    2) isolate the entries that correspond to the sources of interest;
    3) combine / post-process numeric values (ratio, average, …) in order to
       reach the final answer.

Only a subset of the tools below is strictly necessary for the correct plan
that leads to the ground-truth answer (17.5).  The remainder exists to distract
and potentially mislead the agent.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper — very small internal util, *not* exposed as a public tool
# ---------------------------------------------------------------------------

def _query_db(query: str, params: tuple = (), db_path: Optional[str] = None) -> List[tuple]:
    path = db_path or DB_PATH
    with sqlite3.connect(path) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_all_sources(db_path: Optional[str] = None) -> List[str]:
    """Return a list with the *names* of every source in the DB (str)."""
    rows = _query_db("SELECT name FROM sources ORDER BY name;", db_path=db_path)
    return [r[0] for r in rows]


def list_sources_by_category(category: str, db_path: Optional[str] = None) -> List[str]:
    """Return the sources whose *category* matches the provided value."""
    rows = _query_db(
        "SELECT name FROM sources WHERE category = ? ORDER BY name;", (category,), db_path
    )
    return [r[0] for r in rows]


def get_dividends_for_year(year: int, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return **all** dividend entries (every source) that belong to *year*.

    Each entry is a mapping of the form:
        {"source": <str>, "amount": <float>}
    """
    query = (
        """
        SELECT s.name, dr.amount
        FROM dividend_records dr
        JOIN sources       s  ON s.id        = dr.source_id
        JOIN fiscal_years  fy ON fy.id       = dr.fiscal_year_id
        WHERE fy.year = ?
        ORDER BY s.name;
        """
    )
    rows = _query_db(query, (year,), db_path)
    return [{"source": r[0], "amount": float(r[1])} for r in rows]


def filter_dividend_by_source(dividends_list: List[Dict[str, Any]], source_name: str) -> float:
    """Given a *dividends_list* obtained from `get_dividends_for_year`, extract the
    *amount* that belongs to *source_name*.

    Raises ValueError if the requested source is not present in the list.
    """
    for entry in dividends_list:
        if entry["source"].lower() == source_name.lower():
            return float(entry["amount"])
    raise ValueError(f"Source '{source_name}' not found in provided list.")


def calculate_ratio(numerator: float, denominator: float, *, precision: int = 1) -> float:
    """Return *numerator ÷ denominator* rounded to *precision* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero when calculating ratio.")
    return round(numerator / denominator, precision)

# ----------------------------------------------------------------------------
# Extra / potentially distracting helper tools
# ----------------------------------------------------------------------------

def calculate_average(values: List[float], *, precision: int = 2) -> float:
    """Return the arithmetic mean of *values* rounded to *precision* decimals."""
    if not values:
        raise ValueError("Empty 'values' list – cannot compute average.")
    return round(sum(values) / len(values), precision)


def get_total_dividends_for_year(year: int, db_path: Optional[str] = None) -> float:
    """Return the *total* dividends (all sources aggregated) for *year* (noise)."""
    dividends = get_dividends_for_year(year, db_path=db_path)
    return sum(entry["amount"] for entry in dividends)

