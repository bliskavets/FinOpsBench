import sqlite3
from typing import List, Tuple, Optional

"""
A toolbox for interacting with the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The tools are intentionally designed so that the answer to the target
question (growth rate in the risk-free interest rate from 2004 → 2005) can be
reached only after **several hops**:

1. Identify the canonical metric name from a possibly ambiguous alias.
2. Retrieve the internal `metric_id` for that name.
3. Fetch the numeric values for the two relevant years.
4. Compute the percentage change.

A handful of extra helpers are provided to increase the action space and to
potentially confuse less capable agents.  None of the "distractor" tools are
required for the optimal solution path but they behave correctly when called.
"""

_DB_PATH = "synthetic_finance.db"  # default location created by the generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a sqlite3 connection (read-only mode)."""
    return sqlite3.connect(db_path or _DB_PATH, check_same_thread=False)

# ---------------------------------------------------------------------------
# Primary tool set (needed for the correct answer)
# ---------------------------------------------------------------------------

def list_available_metrics(db_path: Optional[str] = None) -> List[str]:
    """Return every canonical metric name stored in the MetricCatalog table."""
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT metric_name FROM MetricCatalog ORDER BY metric_name ASC")
    return [row[0] for row in cur.fetchall()]


def resolve_metric_alias(alias: str, db_path: Optional[str] = None) -> Optional[str]:
    """Return the *canonical* metric name that corresponds to *alias*.

    If the alias is unknown, `None` is returned.  Matching is case-insensitive.
    """
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT metric_id FROM MetricAlias WHERE alias = ?", (alias.lower(),))
    row = cur.fetchone()
    if not row:
        return None
    metric_id = row[0]
    cur.execute("SELECT metric_name FROM MetricCatalog WHERE metric_id = ?", (metric_id,))
    return cur.fetchone()[0]


def get_metric_id(metric_name: str, db_path: Optional[str] = None) -> int:
    """Return the internal *metric_id* associated with *metric_name*.

    Raises an error if the name is unknown.
    """
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT metric_id FROM MetricCatalog WHERE metric_name = ?", (metric_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown metric name: {metric_name}")
    return int(row[0])


def get_yearly_metric(metric_id: int, year: int, db_path: Optional[str] = None) -> float:
    """Return the *value* stored for (*metric_id*, *year*) in YearlyMetric.

    If no value exists, a ValueError is raised.
    """
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT value FROM YearlyMetric WHERE metric_id = ? AND year = ?",
        (metric_id, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No entry for metric_id={metric_id}, year={year}")
    return float(row[0])


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change (\u0394%) from *old_value* → *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not needed for the shortest path)
# ---------------------------------------------------------------------------

def get_country_metric(country_code: str, metric_name: str, year: int, db_path: Optional[str] = None) -> Optional[float]:
    """Retrieve a metric value for a specific *country* and *year* (if any).

    The table is sparsely populated and largely irrelevant to the main task.
    Returns `None` when the combination is absent.
    """
    conn = _get_conn(db_path)
    cur = conn.cursor()
    # Resolve name → id first (this reuses the primary tools internally)
    try:
        m_id = get_metric_id(metric_name, db_path)
    except ValueError:
        return None
    cur.execute(
        "SELECT value FROM CountryMetric WHERE country_code = ? AND metric_id = ? AND year = ?",
        (country_code.upper(), m_id, year),
    )
    row = cur.fetchone()
    return float(row[0]) if row else None


def list_countries(db_path: Optional[str] = None) -> List[str]:
    """Return a list of country codes available in the Country table."""
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT country_code FROM Country ORDER BY country_code")
    return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# End of file
# ---------------------------------------------------------------------------