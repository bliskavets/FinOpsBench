import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple

"""A richer (and noisier) toolset that works with the augmented synthetic finance database.
Every function below is intended to be callable by an LLM-based agent.  Human-readable
names and doc-strings are therefore important.

NOTE:  These tools purposefully expose *only* curated slices of the underlying schema –
there is no raw SQL escape hatch.  An agent must compose multiple tool calls to arrive at
complex answers, e.g. calculating the mean cash-flow for a set of years.
"""

###############################################################################
# Internal helpers (not intended to be called by an agent)
###############################################################################

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _connect() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic finance database not found. Have you run synthetic_db_generator_augmented.py?"
        )
    # `check_same_thread=False` allows re-entrancy should the host framework use
    # threads.  The DB is read-only in our tools, so concurrency is safe.
    return sqlite3.connect(str(_DB_PATH), check_same_thread=False)


def _get_metric_id(cursor: sqlite3.Cursor, metric_name: str) -> int:
    row = cursor.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,)).fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' does not exist in the database.")
    return row[0]

###############################################################################
# Public – Agent-callable tools
###############################################################################

def list_all_metrics() -> List[str]:
    """Return the names of all financial metrics stored in the database."""
    with _connect() as conn:
        rows = conn.execute("SELECT name FROM metrics ORDER BY name ASC;").fetchall()
    return [r[0] for r in rows]


def get_available_years_for_metric(metric: str) -> List[int]:
    """Return a sorted list of years for which *metric* has recorded values."""
    with _connect() as conn:
        cur = conn.cursor()
        metric_id = _get_metric_id(cur, metric)
        rows = cur.execute(
            "SELECT DISTINCT year FROM yearly_financials WHERE metric_id = ? ORDER BY year ASC;",
            (metric_id,),
        ).fetchall()
    return [r[0] for r in rows]


def filter_years_between(years: List[int], start_year: int, end_year: int) -> List[int]:
    """Utility helper – keep only the years that fall inside [start_year, end_year]."""
    return [y for y in years if start_year <= y <= end_year]


def get_metric_amount(metric: str, year: int) -> float:
    """Fetch the *amount_millions* for *metric* in *year*.

    Raises:
        ValueError if no such record exists.
    """
    with _connect() as conn:
        cur = conn.cursor()
        metric_id = _get_metric_id(cur, metric)
        row = cur.execute(
            """
            SELECT amount_millions
            FROM yearly_financials
            WHERE metric_id = ? AND year = ?;
            """,
            (metric_id, year),
        ).fetchone()
        if row is None:
            raise ValueError(f"No data for metric '{metric}' in year {year}.")
    return float(row[0])


def compute_arithmetic_mean(numbers: List[float]) -> float:
    """Return the arithmetic mean of *numbers*.

    The caller must ensure *numbers* is non-empty.
    """
    if not numbers:
        raise ValueError("compute_arithmetic_mean received an empty list.")
    return sum(numbers) / len(numbers)

# ---------------------------------------------------------------------------
# Distraction / supplementary tools (not required for the correct solution)
# ---------------------------------------------------------------------------

def get_macro_indicator_value(indicator: str, year: int) -> float:
    """Return a macro-economic indicator value for *year*.

    Example indicators include 'GDP_Growth', 'CPI', etc.  This information is
    NOT needed for the current task but is provided to create a more realistic
    (and potentially distracting) environment.
    """
    with _connect() as conn:
        row = conn.execute(
            "SELECT value FROM macro_indicators WHERE indicator = ? AND year = ?;",
            (indicator, year),
        ).fetchone()
        if row is None:
            raise ValueError(f"No macro indicator '{indicator}' for year {year}.")
    return float(row[0])


def get_project_capex(project_name: str, year: int) -> float:
    """Return the capital expenditure (in millions) for *project_name* in *year*.

    This is another noise tool to add plausible but irrelevant information.
    """
    with _connect() as conn:
        row = conn.execute(
            "SELECT capex_millions FROM projects WHERE name = ? AND year = ?;",
            (project_name, year),
        ).fetchone()
        if row is None:
            raise ValueError(f"Project '{project_name}' not found in year {year}.")
    return float(row[0])