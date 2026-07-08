import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Optional

"""
Augmented Tool Layer
====================
These helpers sit on top of the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.  They purposely expose only semantic
operations – never raw SQL – so that an agent must chain a few of them together
(list → inspect → aggregate) to recover the final answer.  Several decoy or
side-information utilities are also provided to enlarge the search space and
act as potential distractions.
"""

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the augmented finance DB."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# High-level discovery tools (harmless, potentially distracting)
# ---------------------------------------------------------------------------

def list_categories() -> List[str]:
    """Return all metric categories available in the database (alphabetical)."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT category_name FROM metric_categories ORDER BY category_name ASC")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def describe_metric(metric_name: str) -> Optional[str]:
    """Provide the free-text description of a metric, if any."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT description FROM metrics WHERE name = ?",
            (metric_name.lower(),),
        )
        row = cur.fetchone()
    return None if row is None else row[0]


def get_currency_for_metric(metric_name: str) -> Optional[str]:
    """Return the currency symbol assigned to the given metric (decoy helper)."""
    query = (
        """
        SELECT currencies.symbol
        FROM metrics
        JOIN metric_currency USING (metric_id)
        JOIN currencies        USING (currency_code)
        WHERE metrics.name = ?
        """
    )
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (metric_name.lower(),))
        row = cur.fetchone()
    return None if row is None else row[0]


def get_random_footnote(metric_name: str) -> Optional[str]:
    """Return an arbitrary footnote attached to a metric (if present).  Pure fluff."""
    query = (
        "SELECT note_text FROM footnotes f JOIN metrics m ON f.metric_id = m.metric_id "
        "WHERE m.name = ? LIMIT 1"
    )
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (metric_name.lower(),))
        row = cur.fetchone()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Core analytical tools required to reach the answer
# ---------------------------------------------------------------------------

def list_metric_names_in_category(category_name: str) -> List[str]:
    """Given a category (e.g. "option pricing model"), list the metric names inside it."""
    sql = (
        "SELECT m.name FROM metrics m "
        "JOIN metric_categories c ON m.category_id = c.category_id "
        "WHERE c.category_name = ? ORDER BY m.name ASC"
    )
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (category_name.lower(),))
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_years_for_metric(metric_name: str) -> List[int]:
    """Return the fiscal years for which a metric holds data (ascending)."""
    sql = (
        "SELECT year FROM yearly_metric_values v "
        "JOIN metrics m ON v.metric_id = m.metric_id "
        "WHERE m.name = ? ORDER BY year ASC"
    )
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (metric_name.lower(),))
        rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def get_metric_value_for_year(metric_name: str, year: int) -> Optional[float]:
    """Fetch the numeric value of a metric for a specific year."""
    sql = (
        "SELECT value FROM yearly_metric_values v "
        "JOIN metrics m ON v.metric_id = m.metric_id "
        "WHERE m.name = ? AND v.year = ?"
    )
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (metric_name.lower(), year))
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_all_values_for_metric(metric_name: str) -> Dict[int, float]:
    """Convenience helper returning a {year: value} mapping for the metric."""
    sql = (
        "SELECT year, value FROM yearly_metric_values v "
        "JOIN metrics m ON v.metric_id = m.metric_id "
        "WHERE m.name = ?"
    )
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, (metric_name.lower(),))
        rows = cur.fetchall()
    return {int(year): float(val) for year, val in rows}
