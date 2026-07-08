"""tools_augmented.py
A richer toolset built on top of the augmented `synthetic_finance.db`.
Each function is an *abstraction* over raw SQL so that an agent has to
chain several calls to solve the task.  Only a subset of the tools are
strictly required, the others are plausible distractions.
"""

import sqlite3
from functools import lru_cache
from typing import List, Union

_DB_PATH = "synthetic_finance.db"


# -------------------------------------------------------------------------
# Internal helpers
# -------------------------------------------------------------------------


@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Return a cached connection to the SQLite database."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# -------------------------------------------------------------------------
# Core (useful) tools
# -------------------------------------------------------------------------


def get_entity_id(entity_name: str) -> int:
    """Return the internal numeric id for *entity_name*.

    Parameters
    ----------
    entity_name : str
        The name of the entity, e.g. "peer group".

    Returns
    -------
    int
        Primary-key id from the `entities` table.
    """
    cur = _get_connection().cursor()
    cur.execute("SELECT id FROM entities WHERE name = ?;", (entity_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown entity: {entity_name!r}")
    return int(row["id"])


def list_years_for_entity(entity_id: int) -> List[int]:
    """List all years for which *entity_id* has total-return data (sorted)."""
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT DISTINCT year FROM yearly_total_return
        WHERE entity_id = ? ORDER BY year;
        """,
        (entity_id,),
    )
    return [int(r["year"]) for r in cur.fetchall()]


def get_total_return(entity_id: int, year: int) -> float:
    """Fetch total-return index value for (entity_id, year)."""
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT total_value FROM yearly_total_return
        WHERE entity_id = ? AND year = ?;
        """,
        (entity_id, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No return for entity_id={entity_id} in {year}")
    return float(row["total_value"])


def percentage_change(start: float, end: float) -> float:
    """Compute *end* vs *start* percentage change (positive => increase).

    Example
    -------
    >>> percentage_change(137, 175)
    27.737226277...  # (~27.73%)
    """
    if start == 0:
        raise ZeroDivisionError("start value cannot be zero when computing percentage change")
    return (end - start) / start * 100.0


def format_percentage(value: float, decimals: int = 2, truncate: bool = False) -> str:
    """Return *value* formatted as a percentage string.

    If *truncate* is True, the number is truncated (not rounded) to the
    specified number of decimals.
    """
    if truncate:
        factor = 10 ** decimals
        value = int(value * factor) / factor
    return f"{value:.{decimals}f}".rstrip("0").rstrip(".") + "%"


# -------------------------------------------------------------------------
# Supplementary / distractor tools (not required but plausible)
# -------------------------------------------------------------------------


def list_entities_by_category(category: str = "index") -> List[str]:
    """Return entity names that belong to *category* (default 'index')."""
    cur = _get_connection().cursor()
    cur.execute("SELECT name FROM entities WHERE category = ? ORDER BY name;", (category,))
    return [r["name"] for r in cur.fetchall()]


def get_macro_indicator(indicator_name: str, date: str) -> float:
    """Fetch a macro-economic indicator value (mostly irrelevant for this task)."""
    cur = _get_connection().cursor()
    cur.execute(
        "SELECT value FROM macro_indicators WHERE indicator_name = ? AND date = ?;",
        (indicator_name, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("Indicator value not found")
    return float(row["value"])


def latest_sentiment_score(entity_name: str) -> float:
    """Return the most recent news-sentiment score for *entity_name* (noise)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM entities WHERE name = ?;", (entity_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError("Unknown entity name")
    entity_id = int(row["id"])
    cur.execute(
        """
        SELECT sentiment FROM news_sentiment
        WHERE entity_id = ? ORDER BY date DESC LIMIT 1;
        """,
        (entity_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("No sentiment data for entity")
    return float(row["sentiment"])


__all__ = [
    # Core
    "get_entity_id",
    "list_years_for_entity",
    "get_total_return",
    "percentage_change",
    "format_percentage",
    # Extras (noise)
    "list_entities_by_category",
    "get_macro_indicator",
    "latest_sentiment_score",
]
