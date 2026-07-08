"""tools_augmented.py – A richer toolbox wrapped around the augmented
SQLite finance database created by `synthetic_db_generator_augmented.py`.
All helpers are small, single-responsibility wrappers so that solving the
primary task (percent change in Entergy's debt-to-capital ratio) will
require chaining several of them.  Some additional functions expose
distracting information that is *not* required for the solution.
"""

import sqlite3
from typing import Optional, Tuple, List, Dict

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_connection():
    """Open the SQLite database in immutable read-only mode."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Dimension-table lookup tools (needed for the true plan)
# ---------------------------------------------------------------------------

def get_company_id(company_name: str) -> Optional[int]:
    """Return the numeric primary-key ID for a given company name.

    Example
    -------
    >>> get_company_id("Entergy")
    1
    """
    query = "SELECT company_id FROM companies WHERE name = ?;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (company_name,))
        row = cur.fetchone()
        return row[0] if row else None


def get_ratio_id(ratio_name: str) -> Optional[int]:
    """Lookup the ID corresponding to a financial-ratio short name.

    Useful when one needs to retrieve values from the fact table, which
    is keyed by *IDs* instead of human-readable names.
    """
    query = "SELECT ratio_id FROM ratio_definitions WHERE ratio_name = ?;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (ratio_name,))
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Fact-table access tools (granular wrappers)
# ---------------------------------------------------------------------------

def get_ratio_value(ratio_id: int, company_id: int, year: int) -> Optional[float]:
    """Fetch a specific ratio value given foreign-key IDs and year."""
    query = (
        "SELECT ratio_value FROM ratio_values "
        "WHERE ratio_id = ? AND company_id = ? AND year = ?;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (ratio_id, company_id, year))
        row = cur.fetchone()
        return row[0] if row else None


def get_ratio_history_for_company(ratio_name: str, company_name: str) -> List[Tuple[int, float]]:
    """Return an entire time-series list [(year, value), …] for one ratio & company.

    This *can* provide both relevant and irrelevant rows depending on
    the ratio chosen, therefore it is mostly a distractor compared with
    the more surgical combination of `get_ratio_id` + `get_ratio_value`.
    """
    query = (
        "SELECT rv.year, rv.ratio_value "
        "FROM ratio_values rv "
        "JOIN ratio_definitions rd ON rd.ratio_id = rv.ratio_id "
        "JOIN companies c ON c.company_id = rv.company_id "
        "WHERE rd.ratio_name = ? AND c.name = ? "
        "ORDER BY rv.year;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (ratio_name, company_name))
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Generic math/formatting utilities (unchanged from non-augmented version)
# ---------------------------------------------------------------------------

def compute_percent_change(new_value: float, old_value: float, absolute: bool = True) -> float:
    """Compute percentage change from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return abs(pct) if absolute else pct


def format_percentage(value: float, precision: int = 2) -> str:
    """Nicely format a float with trailing percent sign."""
    return f"{value:.{precision}f}%"


# ---------------------------------------------------------------------------
# Purely distracting / bonus tools
# ---------------------------------------------------------------------------

def get_macro_indicators(year: int) -> Optional[Dict[str, float]]:
    """Return macro-economic indicators for a given year (noise)."""
    query = "SELECT gdp_growth, inflation FROM macro_economic_scenarios WHERE year = ?;"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        row = cur.fetchone()
        if row:
            return {"gdp_growth": row[0], "inflation": row[1]}
        return None
