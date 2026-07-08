"""tools_augmented.py
A richer toolset that works with the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

Public-facing functions (those the agent can call) purposely expose higher-level
abstractions rather than raw SQL so that the model must chain several tool
invocations to answer the question.  Several supplementary / decoy tools are
included to increase the action space.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"  # default location for the generated DB

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------


def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the sqlite database."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _metric_id_from_name_or_alias(name_or_alias: str) -> Optional[int]:
    """Return the `metric_id` that corresponds to *either* a canonical name
    in `metrics.metric_name` *or* an alias in `metric_aliases.alias_name`.
    Search is performed case-insensitively.
    """
    q = name_or_alias.lower()
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        # try canonical name first
        cur.execute(
            "SELECT metric_id FROM metrics WHERE LOWER(metric_name)=?", (q,)
        )
        row = cur.fetchone()
        if row:
            return row[0]
        # else fall back to alias
        cur.execute(
            """
            SELECT metric_id FROM metric_aliases
            WHERE LOWER(alias_name)=?
            """,
            (q,),
        )
        row = cur.fetchone()
        if row:
            return row[0]
    return None


# ---------------------------------------------------------------------------
# Public tools – exported for the agent
# ---------------------------------------------------------------------------


def search_metric_names(keyword: str) -> List[str]:
    """Search *both* canonical metric names *and* aliases that contain the
    provided `keyword` (case-insensitive).

    Parameters
    ----------
    keyword : str
        Sub-string to look for.  Example: "net earnings".

    Returns
    -------
    List[str]
        Distinct list of matching names (canonical names and aliases mixed).
        Each entry represents a valid identifier that can subsequently be
        passed to other tools such as `resolve_canonical_metric_name`.
    """
    kw = f"%{keyword.lower()}%"
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_name AS name FROM metrics WHERE LOWER(metric_name) LIKE ?
            UNION
            SELECT alias_name AS name FROM metric_aliases WHERE LOWER(alias_name) LIKE ?
            ORDER BY name
            """,
            (kw, kw),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def resolve_canonical_metric_name(name_or_alias: str) -> str:
    """Given *either* a canonical metric name or an alias, return the *canonical*
    metric name.

    Useful when a user only knows an alias but needs the official name for
    subsequent calls.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        # direct match first
        cur.execute(
            "SELECT metric_name FROM metrics WHERE LOWER(metric_name)=?",
            (name_or_alias.lower(),),
        )
        row = cur.fetchone()
        if row:
            return row[0]
        # alias lookup
        cur.execute(
            """
            SELECT m.metric_name
            FROM metric_aliases a
            JOIN metrics m ON m.metric_id = a.metric_id
            WHERE LOWER(a.alias_name)=?
            """,
            (name_or_alias.lower(),),
        )
        row = cur.fetchone()
        if row:
            return row[0]
    raise ValueError(f"'{name_or_alias}' is neither a known metric nor an alias.")


def get_metric_value(metric_name: str, fiscal_year: int) -> float:
    """Return the *value_millions* for a given canonical metric name & year.

    Parameters
    ----------
    metric_name : str
        Canonical metric name (use `resolve_canonical_metric_name` if you have an
        alias).
    fiscal_year : int
        Desired fiscal year, e.g. 2018.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT mv.value_millions
            FROM metrics m
            JOIN metric_values mv ON mv.metric_id = m.metric_id
            JOIN fiscal_years fy ON fy.fiscal_year_id = mv.fiscal_year_id
            WHERE LOWER(m.metric_name)=? AND fy.year=?
            LIMIT 1
            """,
            (metric_name.lower(), fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value found for metric '{metric_name}' in fiscal year {fiscal_year}."
        )
    return float(row[0])


def list_available_years(metric_name: str) -> List[int]:
    """Get all fiscal years for which we have data for `metric_name`.  Helpful if
    the user is unsure whether a particular year exists.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fy.year
            FROM metrics m
            JOIN metric_values mv ON mv.metric_id = m.metric_id
            JOIN fiscal_years fy ON fy.fiscal_year_id = mv.fiscal_year_id
            WHERE LOWER(m.metric_name)=?
            ORDER BY fy.year
            """,
            (metric_name.lower(),),
        )
        rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def get_metric_category(metric_name: str) -> str:
    """Return the *category* that a metric belongs to (e.g., 'profit', 'revenue').
    This tool is mostly informational / potentially distracting.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT category FROM metrics WHERE LOWER(metric_name)=?",
            (metric_name.lower(),),
        )
        row = cur.fetchone()
    if row and row[0] is not None:
        return row[0]
    return "unknown"


def calculate_percentage_change(previous_value: float, new_value: float) -> float:
    """Compute standard percentage change: ((new - previous) / previous) * 100."""
    if previous_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change when previous value is 0.")
    return (new_value - previous_value) / previous_value * 100


# ---------------------------------------------------------------------------
# Additional *decoy* tools (not needed for the final answer) – they broaden the
# search space and may lure an unskilled agent.
# ---------------------------------------------------------------------------


def fetch_random_metric_example() -> Tuple[str, float]:
    """Return a random (metric_name, value) pair from *any* year.  Purely for
    distraction; not useful for the specific question.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT m.metric_name, mv.value_millions
            FROM metric_values mv
            JOIN metrics m ON m.metric_id = mv.metric_id
            ORDER BY RANDOM()
            LIMIT 1
            """
        )
        row = cur.fetchone()
    return row[0], row[1]