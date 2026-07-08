"""Tools for the *augmented* synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

The schema purposely stores many different financial components per year
(net_revenue, operating_expense, tax_expense, …).  Only the rows where
component == "net_revenue" are actually required to solve the task, but the
agent has no prior knowledge of that.

The tools below expose *narrow*, human-readable functions – an agent must
combine them (multiple hops) to get the two net-revenue figures and then
compute the percentage difference.

All amounts are in *millions of dollars*.
"""

from pathlib import Path
from typing import List
import sqlite3

# ---------------------------------------------------------------------------
# Internal helpers – NOT exported as tools
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection using URI mode."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_years_with_financial_data() -> List[int]:
    """Return all fiscal years present in the database (sorted ascending)."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT DISTINCT year FROM revenue_components ORDER BY year ASC;")
        return [int(r[0]) for r in cur.fetchall()]


def list_components_for_year(year: int) -> List[str]:
    """List every component stored for the given *year*.

    Example components: "net_revenue", "operating_expense", etc.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            "SELECT component FROM revenue_components WHERE year = ? ORDER BY component ASC;",
            (year,),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError(f"Year {year} not found in database.")
        return [str(r[0]) for r in rows]


def get_component_amount(year: int, component: str) -> float:
    """Return the *amount* (in millions) for a specific component in the given year."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM revenue_components
            WHERE year = ? AND component = ?
            LIMIT 1;
            """,
            (year, component),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Component '{component}' for year {year} not found in the database."
            )
        return float(row[0])


def compute_percent_change(old_value: float, new_value: float, rounding: int = 2) -> float:
    """Compute percent change from *old_value* to *new_value*.

    Formula: 100 × (new − old) / old.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change when baseline is zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, rounding)

# ---------------------------------------------------------------------------
# *Distractor* tools – not strictly needed but may lure a careless agent
# ---------------------------------------------------------------------------

def get_random_component_amount(year: int) -> float:
    """Return a random (but deterministic) component amount for *year*.

    This tool is **not** necessary for the optimal solution; it exists
    solely to increase the action-space.
    """
    # We simply pick the first row after ordering components alphabetically.
    components = list_components_for_year(year)
    first_comp = components[0]
    return get_component_amount(year, first_comp)
