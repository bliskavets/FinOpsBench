"""
Tools for the *augmented* synthetic finance database.

The DB created by `synthetic_db_generator_augmented.py` is intentionally more
complex than the base one.  Instead of a single table we now have a small
relational model with indirections.  These helper functions constitute the only
surface an agent can use to retrieve information.  They purposefully expose
just a slice of the underlying schema so that the agent must chain several tool
invocations in order to reach the final numbers.

NOTE:  No direct SQL is allowed for external callers – the low-level helper
`_run_query` is kept private to this module.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict, Optional, Tuple

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT a public tool)
###############################################################################

def _run_query(sql: str, params: Tuple | None = None):
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tool functions – anything added here must also be registered in TOOLS
###############################################################################

def list_all_entities() -> List[str]:
    """Return the canonical names for every entity stored in the DB."""
    rows = _run_query("SELECT name FROM entities ORDER BY name;")
    return [r[0] for r in rows]


def search_entities(keyword: str) -> List[str]:
    """Fuzzy search for entities whose *canonical* name or *alias* contains the
    supplied keyword (case-insensitive).
    Returns canonical names (no duplicates).
    """
    kw = f"%{keyword.lower()}%"
    rows = _run_query(
        """
        SELECT DISTINCT e.name
        FROM entities e
        LEFT JOIN entity_aliases a ON a.entity_id = e.id
        WHERE lower(e.name)  LIKE ? OR lower(a.alias) LIKE ?
        ORDER BY e.name;
        """,
        (kw, kw),
    )
    return [r[0] for r in rows]


def get_aliases(entity_name: str) -> List[str]:
    """Return all recorded aliases for *entity_name* (canonical must be passed)."""
    rows = _run_query(
        """
        SELECT a.alias
        FROM entity_aliases a
        JOIN entities e ON e.id = a.entity_id
        WHERE e.name = ?
        ORDER BY a.alias;
        """,
        (entity_name,),
    )
    return [r[0] for r in rows]


def list_return_series(entity_name: str) -> List[str]:
    """Return the *series_name* values available for the given entity."""
    rows = _run_query(
        """
        SELECT rs.series_name
        FROM return_series rs
        JOIN entities e ON e.id = rs.entity_id
        WHERE e.name = ?
        ORDER BY rs.series_name;
        """,
        (entity_name,),
    )
    return [r[0] for r in rows]


def get_series_years(entity_name: str, series_name: str) -> List[int]:
    """Return the list of years for which we have observations for the series."""
    rows = _run_query(
        """
        SELECT ro.year
        FROM return_observations ro
        JOIN return_series rs ON rs.id = ro.series_id
        JOIN entities e       ON e.id  = rs.entity_id
        WHERE e.name = ? AND rs.series_name = ?
        ORDER BY ro.year;
        """,
        (entity_name, series_name),
    )
    return [r[0] for r in rows]


def get_return_value(entity_name: str, series_name: str, year: int) -> float:
    """Return a single numeric observation for (entity, series, year)."""
    rows = _run_query(
        """
        SELECT ro.value
        FROM return_observations ro
        JOIN return_series rs ON rs.id = ro.series_id
        JOIN entities e       ON e.id  = rs.entity_id
        WHERE e.name = ? AND rs.series_name = ? AND ro.year = ?;
        """,
        (entity_name, series_name, year),
    )
    if not rows:
        raise ValueError("No observation found for the given parameters.")
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# Convenience wrappers (these *could* let the agent cheat by wrapping multiple
# hops, but we deliberately leave them out – the agent must chain the granular
# tools above.  Nevertheless, a couple of extra –slightly– higher-level helpers
# are provided to serve as red-herrings and distractions.
# ---------------------------------------------------------------------------

def get_sector(entity_name: str) -> Optional[str]:
    """Return the sector for a company (indices will yield None).  Irrelevant for the target question."""
    rows = _run_query(
        "SELECT sector FROM sectors WHERE entity_id = (SELECT id FROM entities WHERE name = ?);",
        (entity_name,),
    )
    return rows[0][0] if rows else None


def compare_latest_returns(entity1: str, entity2: str) -> float:
    """Convenience helper that *appears* useful but hides an implementation detail:
    it simply finds the latest common year for the default series and computes
    the difference.  The agent might adopt it, but it does *not* disclose the
    default series name (5y_cumulative_total_return), forcing the agent to read
    the docstring or test.
    Returns entity1 – entity2 difference.
    """
    series_name = "5y_cumulative_total_return"
    years1 = set(get_series_years(entity1, series_name))
    years2 = set(get_series_years(entity2, series_name))
    common_years = sorted(years1 & years2)
    if not common_years:
        raise ValueError("No common year available for the entities.")
    latest = common_years[-1]
    val1 = get_return_value(entity1, series_name, latest)
    val2 = get_return_value(entity2, series_name, latest)
    return val1 - val2

###############################################################################
# Registry – this is what the agent infrastructure will expose.
###############################################################################

TOOLS: Dict[str, callable] = {
    "list_all_entities": list_all_entities,
    "search_entities": search_entities,
    "get_aliases": get_aliases,
    "list_return_series": list_return_series,
    "get_series_years": get_series_years,
    "get_return_value": get_return_value,
    # Distraction helpers
    "get_sector": get_sector,
    "compare_latest_returns": compare_latest_returns,
}
