import os
import sqlite3
from pathlib import Path
from typing import List, Optional, Union

"""
A richer set of **tools** that operate on the *augmented* synthetic finance
SQLite database produced by ``synthetic_db_generator_augmented.py``.

The functions intentionally expose *business-level* primitives (segment names,
financial metrics, etc.) instead of raw SQL so that a language-model agent must
compose several tool calls to arrive at the final answer.
"""

# ---------------------------------------------------------------------------
# Internal helpers – database connection handling
# ---------------------------------------------------------------------------

_DB_FILENAME = "synthetic_finance.db"


def _db_path() -> Path:
    """Return the path to the SQLite database file.

    Order of precedence (first existing wins):
      1. Environment variable ``SYNTHETIC_FINANCE_DB``
      2. File named *synthetic_finance.db* in the current working directory
      3. File named *synthetic_finance.db* one directory above this file
    """
    env = os.getenv("SYNTHETIC_FINANCE_DB")
    if env:
        return Path(env).expanduser().resolve()

    cwd_candidate = Path.cwd() / _DB_FILENAME
    if cwd_candidate.exists():
        return cwd_candidate

    return Path(__file__).resolve().parent.parent / _DB_FILENAME


def _get_connection() -> sqlite3.Connection:
    """Obtain a *read-only* SQLite connection to the finance database."""
    return sqlite3.connect(str(_db_path()))


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return the list of all *canonical* business-segment names available in
    the database, sorted alphabetically."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name ASC;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def resolve_segment_name(name_or_alias: str) -> Optional[str]:
    """Resolve *any* segment reference – canonical name or known alias – to its
    canonical name.

    Args:
        name_or_alias: A string that might be either the official segment name
            (e.g. "Home and Networks Mobility") or an alias (e.g. "HN Mobility").

    Returns:
        Canonical segment name if resolution is successful, otherwise ``None``.
    """
    conn = _get_connection()
    cur = conn.cursor()

    # 1) Direct hit in canonical names
    cur.execute("SELECT name FROM segments WHERE LOWER(name) = LOWER(?);", (name_or_alias,))
    row = cur.fetchone()
    if row:
        conn.close()
        return row[0]

    # 2) Try aliases
    cur.execute(
        """
        SELECT s.name
          FROM segment_aliases a
          JOIN segments s USING(segment_id)
         WHERE LOWER(a.alias) = LOWER(?)
        """,
        (name_or_alias,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_segment_id(canonical_name: str) -> Optional[int]:
    """Return the "segment_id" (primary-key) for a given *canonical* name."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT segment_id FROM segments WHERE name = ?;", (canonical_name,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def list_available_metrics(segment_id: int) -> List[str]:
    """List all metric identifiers (e.g. ``net_sales``) recorded for the
    specified segment."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT metric FROM financial_metrics WHERE segment_id = ? ORDER BY metric ASC;",
        (segment_id,),
    )
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def list_years_for_metric(segment_id: int, metric: str) -> List[int]:
    """Return a sorted list of fiscal years that contain a value for the given
    ``(segment, metric)`` pair."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT year FROM financial_metrics WHERE segment_id = ? AND metric = ? ORDER BY year ASC;",
        (segment_id, metric),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_financial_metric_value(segment_id: int, metric: str, year: int) -> Optional[Union[int, float]]:
    """Retrieve a single numeric **value** from ``financial_metrics``.

    Args:
        segment_id: The identifier obtained from :pyfunc:`get_segment_id`.
        metric: A metric label such as ``net_sales`` or ``operating_earnings``.
        year:  Four-digit fiscal year (e.g. 2007).

    Returns:
        The metric value (``int``/``float``) if present, otherwise ``None``.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
          FROM financial_metrics
         WHERE segment_id = ? AND metric = ? AND year = ?;
        """,
        (segment_id, metric, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Supplemental / distraction tools (agents *might* call these, but the
# correct reasoning chain need not).
# ---------------------------------------------------------------------------

def get_currency_description(code: str) -> Optional[str]:
    """Return the long description for a currency code (e.g. ``"USD"`` →
    ``"United States Dollar"``)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT description FROM currency WHERE code = ?;", (code.upper(),))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


__all__ = [
    "list_segments",
    "resolve_segment_name",
    "get_segment_id",
    "list_available_metrics",
    "list_years_for_metric",
    "get_financial_metric_value",
    # Supplemental
    "get_currency_description",
]