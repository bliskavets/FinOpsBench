import os
import sqlite3
from typing import List, Dict, Tuple

"""
High-level helper tools that wrap the *augmented* synthetic_finance.db produced
by `synthetic_db_generator_augmented.py`.

The schema is intentionally richer than in the minimal version and therefore
all data access goes through small, single-purpose functions so that an agent
must chain several tool invocations to obtain the final answer.

Schema reminder (SQLite):

1. fiscal_years(id, year, start_date, end_date)
2. metrics(id, name, unit)
3. year_metrics(year_id, metric_id, value)
4. tax_rate_adjustments(year_id, note, delta)   # NOT NEEDED to answer Q

Only by resolving *ids* for the relevant fiscal years and the
"effective_tax_rate" metric and then querying `year_metrics` can one recover
the needed numbers.  Utility functions below expose exactly those atomic
operations.  A separate helper, `compute_average`, performs the arithmetic
mean rounding step required by the task, but it does *not* fetch any data.
"""

# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------

_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _connect():
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Public tools – designed to be called by an LLM agent.
# ---------------------------------------------------------------------------

def list_all_fiscal_years() -> List[int]:
    """Return every fiscal year present in the database in descending order."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM fiscal_years ORDER BY year DESC;")
        return [row[0] for row in cur.fetchall()]


def list_available_metrics() -> List[str]:
    """Return the *names* of all financial metrics tracked in the DB."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_year_id(fiscal_year: int) -> int:
    """Map a calendar year (e.g. 2010) to its internal row id in `fiscal_years`."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM fiscal_years WHERE year = ?;", (fiscal_year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {fiscal_year} not found in database.")
        return int(row[0])


def get_metric_id(metric_name: str) -> int:
    """Return the internal id for the given metric name (case-sensitive)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in database.")
        return int(row[0])


def fetch_metric_value(year_id: int, metric_id: int) -> float:
    """
    Fetch the *numeric* value for the specified (year_id, metric_id) pair.
    A ValueError is raised if the combination is absent.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM year_metrics WHERE year_id = ? AND metric_id = ?;",
            (year_id, metric_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No metric value recorded for the provided IDs.")
        return float(row[0])


def compute_average(values: List[float]) -> float:
    """Return the arithmetic mean of *values*, rounded to a single decimal place."""
    if not values:
        raise ValueError("At least one numeric value is required to compute an average.")
    return round(sum(values) / len(values), 1)


# ---------------------------------------------------------------------------
# Distraction / bonus utilities (not required for the correct plan)
# ---------------------------------------------------------------------------

def get_interest_income(year: int) -> float:
    """Return the randomly-generated interest income (USDm) for a year (noise)."""
    y_id = get_year_id(year)
    m_id = get_metric_id("interest_income")
    return fetch_metric_value(y_id, m_id)


def get_tax_rate_adjustment_note(year: int) -> str:
    """Return any recorded adjustment note for the given year (always 'None')."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT note
            FROM tax_rate_adjustments tra
            JOIN fiscal_years fy ON fy.id = tra.year_id
            WHERE fy.year = ?;
            """,
            (year,),
        )
        row = cur.fetchone()
        return row[0] if row else "No adjustment available"


# Re-export names for the agent loader
__all__ = [
    "list_all_fiscal_years",
    "list_available_metrics",
    "get_year_id",
    "get_metric_id",
    "fetch_metric_value",
    "compute_average",
    "get_interest_income",
    "get_tax_rate_adjustment_note",
]
