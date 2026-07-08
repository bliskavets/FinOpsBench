"""tools_augmented.py

An expanded toolset that operates on the *augmented* synthetic_finance.db.
The goal is to expose multiple granular utilities so that an agent must
compose several of them to arrive at the final answer (the change in
net-revenue between 2007 and 2006) while also navigating around
non-essential information.

The DB schema (see synthetic_db_generator_augmented.py) contains these
relevant tables:

• fiscal_year(year INTEGER PRIMARY KEY, start_date TEXT, end_date TEXT)
• financial_metric(id, year, name, amount)        ← contains net_revenue
• revenue_component(id, year, component, amount)  ← decoy noise
• segment_revenue(id, year, segment, revenue)     ← decoy noise

Only *financial_metric* is strictly required to answer the question, but
many helper/decoy tools are provided to increase the search space.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the finance DB."""
    # The mode=ro flag prevents writes from tool callers.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Core information-retrieval tools
# ---------------------------------------------------------------------------

def get_available_years() -> List[int]:
    """List all fiscal years present in the database in ascending order."""
    with _ro_connection() as conn:
        rows = conn.execute("SELECT year FROM fiscal_year ORDER BY year;").fetchall()
        return [r[0] for r in rows]


def get_metric_names_for_year(year: int) -> List[str]:
    """Return distinct financial-metric names recorded for *year*.

    Example
    -------
    >>> get_metric_names_for_year(2007)
    ['ebitda', 'gross_revenue', 'net_revenue', 'operating_income']
    """
    with _ro_connection() as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT name
            FROM financial_metric
            WHERE year = ?
            ORDER BY name;
            """,
            (year,),
        ).fetchall()
        return [r[0] for r in rows]


def get_metric_amount(year: int, metric_name: str) -> float:
    """Fetch the *amount* for a given metric and year.

    Raises
    ------
    ValueError if the specified combination is not found.
    """
    with _ro_connection() as conn:
        row = conn.execute(
            """SELECT amount FROM financial_metric
               WHERE year = ? AND name = ?;""",
            (year, metric_name),
        ).fetchone()
        if row is None:
            raise ValueError(f"No metric '{metric_name}' recorded for year {year}.")
        return float(row[0])

# ---------------------------------------------------------------------------
# Generic math helpers
# ---------------------------------------------------------------------------

def compute_difference(later_value: float, earlier_value: float) -> float:
    """Return *later_value − earlier_value* (simple subtraction)."""
    return later_value - earlier_value


def add_values(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers (decoy utility)."""
    return sum(values)

# ---------------------------------------------------------------------------
# Presentation helpers (may be chained at the end)
# ---------------------------------------------------------------------------

def format_one_decimal(value: float) -> str:
    """Format *value* rounded to one decimal place as a string."""
    return f"{value:.1f}"

# ---------------------------------------------------------------------------
# Decoy / noise tools – these are *not* needed for the correct answer but
# they increase the branching factor so that an uninformed agent may waste
# calls exploring them.
# ---------------------------------------------------------------------------

def list_revenue_components(year: int) -> List[Tuple[str, float]]:
    """Return (component, amount) pairs for all revenue-variance components
    recorded for *year*.
    """
    with _ro_connection() as conn:
        rows = conn.execute(
            """
            SELECT component, amount
            FROM revenue_component
            WHERE year = ?
            ORDER BY component;
            """,
            (year,),
        ).fetchall()
        return [(r[0], float(r[1])) for r in rows]


def list_business_segments() -> List[str]:
    """Return the distinct business segment names present in the DB."""
    with _ro_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT segment FROM segment_revenue ORDER BY segment;"
        ).fetchall()
        return [r[0] for r in rows]


def get_segment_revenue(year: int, segment: str) -> float:
    """Return the revenue for a *segment* in the given *year* (decoy)."""
    with _ro_connection() as conn:
        row = conn.execute(
            """SELECT revenue FROM segment_revenue
               WHERE year = ? AND segment = ?;""",
            (year, segment),
        ).fetchone()
        if row is None:
            raise ValueError(f"Segment '{segment}' not found for year {year}.")
        return float(row[0])