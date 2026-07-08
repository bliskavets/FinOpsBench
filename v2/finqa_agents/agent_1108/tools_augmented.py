import sqlite3
from typing import List, Dict, Tuple

"""
A richer set of abstraction utilities built on top of the *augmented* synthetic
SQLite database produced by *synthetic_db_generator_augmented.py*.
The goal is to offer small, composable operations so that an agent has to
perform several hops to obtain the information required for the final answer.

All functions purposely expose only a limited, high‐level slice of the raw SQL
interface – direct, free-form queries are **not** allowed.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (not exposed to the agent but used internally).
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Run a parameterised SELECT expected to yield exactly one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Query returned no result for params {params}")
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT that can return many rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (visible to the external agent).
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all fiscal years present in the database (ascending order)."""
    rows = _fetch_all("SELECT fiscal_year FROM years ORDER BY fiscal_year ASC", ())
    return [r[0] for r in rows]


def list_available_metrics() -> List[str]:
    """Return the canonical names of all financial metrics stored in the DB."""
    rows = _fetch_all("SELECT name FROM metrics ORDER BY name ASC", ())
    return [r[0] for r in rows]


def get_year_id(fiscal_year: int) -> int:
    """Translate a fiscal year (e.g., 2017) to its internal surrogate key."""
    return int(_fetch_one("SELECT id FROM years WHERE fiscal_year = ?", (fiscal_year,))[0])


def get_metric_id(metric_name: str) -> int:
    """Translate a metric name (e.g., 'net_revenue') to its internal ID."""
    return int(_fetch_one("SELECT id FROM metrics WHERE name = ?", (metric_name,))[0])


def get_metric_description(metric_name: str) -> str:
    """Provide the textual description of a financial metric."""
    return _fetch_one("SELECT description FROM metrics WHERE name = ?", (metric_name,))[0]


def get_metric_value(year_id: int, metric_id: int) -> float:
    """Return the *amount* stored in *metric_values* for the given IDs."""
    return float(
        _fetch_one(
            """
            SELECT amount FROM metric_values
            WHERE year_id = ? AND metric_id = ?
            """,
            (year_id, metric_id),
        )[0]
    )


def get_quarterly_values(year_id: int, metric_id: int) -> List[float]:
    """Return the four quarterly figures for (year, metric).

    This tool is NOT required to answer the target question but may look
    attractive to an uninformed agent, acting as a potential distraction.
    """
    rows = _fetch_all(
        """
        SELECT amount FROM quarterly_values
        WHERE year_id = ? AND metric_id = ?
        ORDER BY quarter ASC
        """,
        (year_id, metric_id),
    )
    return [float(r[0]) for r in rows]


def calculate_percentage_decrease(old_value: float, new_value: float, decimals: int = 1) -> float:
    """Return the percentage *decrease* from *old_value* to *new_value*.

    If *new_value* is larger than *old_value* the result will be negative
    (i.e., an increase).  The final answer is rounded to *decimals* places.
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero for percentage computation")
    pct = ((old_value - new_value) / old_value) * 100
    return round(pct, decimals)

# ---------------------------------------------------------------------------
# Convenience composite helper – still requires two hops (IDs first, values
# second) but shortens the journey a little bit.
# ---------------------------------------------------------------------------

def fetch_metric_amount(fiscal_year: int, metric_name: str) -> float:
    """High-level wrapper that internally resolves IDs and returns the amount."""
    y_id = get_year_id(fiscal_year)
    m_id = get_metric_id(metric_name)
    return get_metric_value(y_id, m_id)
