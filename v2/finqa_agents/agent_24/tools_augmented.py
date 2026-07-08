"""tools_augmented.py

A richer set of abstractions that sit on top of the *augmented* synthetic_finance.db
schema produced by `synthetic_db_generator_augmented.py`.

The file deliberately breaks the path toward the final answer (percentage of
consolidated communities among total communities) into multiple hops so that an
agent needs to:

    1. Resolve a (possibly aliased) category name to an internal identifier.
    2. Pull the numeric metric for that identifier.
    3. Perform the percentage calculation.

Several distraction helpers are included as well – they expose information that
looks plausible but is not required for the current question.
"""

from __future__ import annotations

import sqlite3
from typing import Optional, Union, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be called by an agent directly)
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default path used by the DB generators


def _fetch_one(query: str, params: Tuple[object, ...]) -> Optional[Tuple]:
    """Utility wrapper around sqlite that fetches a single row (if any)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple[object, ...] = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools (intended for agent consumption)
# ---------------------------------------------------------------------------


def resolve_category_identifier(name_or_alias: str) -> Optional[int]:
    """Translate a user-facing category *name* (or *alias*) to its internal id.

    Parameters
    ----------
    name_or_alias : str
        The textual label of the category (e.g. "consolidated", "TOTAL",
        "JV", etc.).  The lookup is **case-insensitive** and checks both the
        canonical `community_category` table as well as `category_aliases`.

    Returns
    -------
    int | None
        The internal numeric identifier for the category or *None* if no match
        could be found.
    """
    # 1) try direct match in community_category
    row = _fetch_one(
        "SELECT id FROM community_category WHERE LOWER(name)=LOWER(?)",
        (name_or_alias,),
    )
    if row is not None:
        return int(row[0])

    # 2) fallback to aliases
    row = _fetch_one(
        "SELECT category_id FROM category_aliases WHERE LOWER(alias)=LOWER(?)",
        (name_or_alias,),
    )
    return int(row[0]) if row is not None else None


def get_metric_value(category_identifier: Union[int, str], metric_name: str) -> int:
    """Retrieve a specific *metric* (e.g. communities, units) for a category.

    The category can be provided either as a canonical/alias name **or** as an
    already-resolved integer id.  This design forces an agent to combine
    `resolve_category_identifier` with this function when it starts with a
    textual label.

    If the metric does not exist, 0 is returned.
    """
    if isinstance(category_identifier, str):
        category_id = resolve_category_identifier(category_identifier)
    else:
        category_id = category_identifier

    if category_id is None:
        return 0

    row = _fetch_one(
        """
        SELECT metric_value
          FROM community_metrics
         WHERE category_id=?
           AND LOWER(metric_name)=LOWER(?)
        """,
        (category_id, metric_name),
    )
    return int(row[0]) if row is not None else 0


def calculate_percentage(part: int, whole: int, precision: int = 2) -> str:
    """Compute a formatted percentage string with the requested precision."""
    if whole == 0:
        return "0%"  # avoid ZeroDivision
    pct = round(part / whole * 100.0, precision)
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)

# ---------------------------------------------------------------------------
# ---------------  Distraction / auxiliary helpers  ------------------------
# ---------------------------------------------------------------------------


def list_all_categories() -> List[str]:
    """Return every canonical category name present in the DB."""
    rows = _fetch_all("SELECT name FROM community_category ORDER BY name")
    return [r[0] for r in rows]


def get_region_communities(region: str, category: str) -> int:
    """Return how many *communities* of a category are in a given region.

    This information is **not needed** for answering our main question but can
    potentially distract a less organised agent.
    """
    category_id = resolve_category_identifier(category)
    if category_id is None:
        return 0
    row = _fetch_one(
        """
        SELECT communities
          FROM region_communities
         WHERE LOWER(region)=LOWER(?)
           AND category_id=?
        """,
        (region, category_id),
    )
    return int(row[0]) if row is not None else 0


def get_units_for_category(category: str) -> int:
    """Shortcut helper to fetch *units* (decoy for our task)."""
    return get_metric_value(category, "units")
