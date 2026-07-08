import os
import sqlite3
from typing import List, Tuple, Union

"""
Tools – Augmented Version
-------------------------
Utility layer that exposes *high-level* helper functions for querying the
augmented star-schema finance database produced by
`synthetic_db_generator_augmented.py`.

Direct SQL access is intentionally hidden from the agent; all interaction must
flow through the functions defined in this module which form the *toolbox* an
agent can rely on.
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# The test harness (or a user) can override the DB path by exporting the
# environment variable below.  Otherwise we fall back to the default file name
# used by the generator scripts.
DB_PATH: str = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query and return *all* rows as a list of tuples."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Tuple:
    """Run a read-only query expected to yield exactly one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for supplied parameters.")
    return row

# ---------------------------------------------------------------------------
# Public – tools available to an agent
# ---------------------------------------------------------------------------

def search_metrics(keyword: str) -> List[str]:
    """Search *metrics* whose description contains *keyword* (case-insensitive)
    and return a list of corresponding *metric_code*s.

    Example:
        >>> search_metrics("revenue")
        ["EQ_REV", "CON_REV"]
    """
    rows = _fetchall(
        """
        SELECT metric_code FROM metrics
        WHERE lower(description) LIKE '%' || lower(?) || '%'
        ORDER BY metric_code;
        """,
        (keyword,),
    )
    return [code for (code,) in rows]


def get_metric_description(metric_code: str) -> str:
    """Return the full description string for *metric_code*."""
    row = _fetchone("SELECT description FROM metrics WHERE metric_code = ?;", (metric_code,))
    return row[0]


def list_years_for_metric(metric_code: str) -> List[int]:
    """Return an ordered list of years for which *metric_code* has data."""
    rows = _fetchall(
        """
        SELECT year FROM financial_data
         WHERE metric_code = ?
         ORDER BY year;
        """,
        (metric_code,),
    )
    return [yr for (yr,) in rows]


def get_metric_value(metric_code: str, year: int) -> float:
    """Return the *value_million* for (metric_code, year)."""
    row = _fetchone(
        """SELECT value_million FROM financial_data WHERE metric_code = ? AND year = ?;""",
        (metric_code, year),
    )
    return float(row[0])


# ---------------------------------------------------------------------------
# Convenience maths / formatting helpers (pure Python – no DB access)
# ---------------------------------------------------------------------------

def calculate_percentage_change(original_value: Union[int, float], new_value: Union[int, float]) -> int:
    """Compute percentage change from *original_value* to *new_value* rounded
    to the nearest integer percentage point.  Negative → decline.
    """
    if original_value == 0:
        raise ValueError("Cannot compute percentage change from zero baseline.")
    pct = (new_value - original_value) / original_value * 100
    return round(pct)


def format_as_percentage(value: Union[int, float]) -> str:
    """Convert a numeric value into a human-readable percentage string.
    Example:  -54  ->  "-54%"""
    return f"{round(value)}%"

# ---------------------------------------------------------------------------
# Distractor tools (provide tempting but irrelevant data)
# ---------------------------------------------------------------------------

def get_consolidated_revenue(year: int) -> float:
    """Return *consolidated* revenues for the given year (decoy metric)."""
    # Hard-code metric lookup to demonstrate indirection; this is a red herring
    return get_metric_value("CON_REV", year)
