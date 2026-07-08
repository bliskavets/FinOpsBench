import os
import sqlite3
from typing import List, Dict, Tuple

"""
tools_augmented.py
------------------
A richer set of helper functions (“tools”) that wrap the *augmented* SQLite
schema produced by `synthetic_db_generator_augmented.py`.

Guiding principles:
1.  Every function is intentionally narrow-scoped so an agent must combine
    several of them (multi-hop) to reach the final answer.
2.  The public interface is **read-only** and side-effect free.  Each call opens
    a fresh connection in read-only mode using the path supplied via the
    `SYNTHETIC_FINANCE_DB` environment variable (default:
    `synthetic_finance.db`).
3.  A handful of *distractor* tools expose data that are irrelevant to the core
    question yet believable in a corporate-finance context.
"""

###############################################################################
# Internal helper — NOT exported                                              #
###############################################################################

def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    db_path = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Core tools (sufficient to solve the task)                                   #
###############################################################################

def get_primary_company_name() -> str:
    """Return the canonical name of the reporting entity (i.e. *“we”*).

    The augmented DB may hold multiple companies.  This helper reveals which
    one corresponds to the scenario description so an agent doesn’t have to
    guess.
    """
    # At the moment the generator inserts exactly one row with this flag; in a
    # real system you might have a dedicated column.  We retrieve the first row
    # alphabetically for determinism.
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY id LIMIT 1")
        return cur.fetchone()[0]

def get_company_id(company_name: str) -> int:
    """Translate a company name into its internal numeric id."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM companies WHERE name = ?", (company_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in DB")
        return row[0]

def list_metric_categories(company_id: int) -> List[str]:
    """Return the distinct metric category names for a given company."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT mc.name
            FROM metrics m
            JOIN metric_categories mc ON m.category_id = mc.id
            WHERE m.company_id = ?
            ORDER BY mc.name
            """,
            (company_id,),
        )
        return [row[0] for row in cur.fetchall()]

def list_metrics_for_company_in_category(company_id: int, category_name: str) -> List[str]:
    """Return all metric names that belong to `category_name` for the company."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT m.name
            FROM metrics m
            JOIN metric_categories mc ON m.category_id = mc.id
            WHERE m.company_id = ? AND mc.name = ?
            ORDER BY m.name
            """,
            (company_id, category_name),
        )
        return [row[0] for row in cur.fetchall()]

def get_metric_id(company_id: int, metric_name: str) -> int:
    """Return the primary key for a (company, metric) combination."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM metrics WHERE company_id = ? AND name = ?",
            (company_id, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found for company_id={company_id}")
        return row[0]

def get_metric_value(metric_id: int, year: int) -> float:
    """Return the numeric value for a metric/year pair."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM metric_year_values WHERE metric_id = ? AND year = ?",
            (metric_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No value for metric_id={metric_id} in {year}")
        return row[0]

def get_year_range(start_year: int, end_year: int) -> List[int]:
    """Return an inclusive list of years, enforcing sane bounds."""
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")
    return list(range(start_year, end_year + 1))

def compute_average(values: List[float], round_to: int = 2) -> float:
    """Return arithmetic mean of numeric iterable rounded to `round_to` decimals."""
    if not values:
        raise ValueError("Cannot compute average of empty list")
    return round(sum(values) / len(values), round_to)

###############################################################################
# Distractor tools (present but unnecessary)                                  #
###############################################################################

def list_executives() -> List[int]:
    """Return unique executive IDs found in the compensation table."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT exec_id FROM executive_compensation ORDER BY exec_id")
        return [row[0] for row in cur.fetchall()]

def get_executive_compensation(exec_id: int, year: int) -> float:
    """Return total (cash + stock) compensation for a given executive/year.
    Purely a distraction; not useful for the main question.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT cash, stock FROM executive_compensation WHERE exec_id = ? AND year = ?",
            (exec_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No compensation data for exec_id={} year={}".format(exec_id, year))
        cash, stock = row
        return cash + stock

###############################################################################
# Export control                                                              #
###############################################################################

__all__ = [
    # Core
    "get_primary_company_name",
    "get_company_id",
    "list_metric_categories",
    "list_metrics_for_company_in_category",
    "get_metric_id",
    "get_metric_value",
    "get_year_range",
    "compute_average",
    # Distractors
    "list_executives",
    "get_executive_compensation",
]