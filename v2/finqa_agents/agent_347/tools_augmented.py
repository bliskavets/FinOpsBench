"""tools_augmented.py
A richer, higher-level toolbox that interacts with the *augmented* synthetic
finance database built by `synthetic_db_generator_augmented.py`.

Compared with the minimal toolset, these helpers expose a more granular and
sometimes overlapping API surface.  An agent can decide which combination of
calls to use.  Several functions are intentionally generic so that multiple
hops are required to reach the final answer for the target question.

No raw SQL access is exposed.  Each public function has a concise docstring
that will be shown verbatim to the agent.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

_DB_FILENAME = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SQL query and return *all* rows."""
    uri = f"file:{_DB_FILENAME}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows


def _resolve_region_id(possible_name: str) -> int:
    """Return the internal *region_id* for *possible_name*.

    The lookup first attempts an exact match on the canonical name.  If that
    fails, all aliases will be searched.  A ValueError is raised when the
    input cannot be resolved.
    """
    # 1) attempt exact match on canonical_name
    rows = _query_db(
        "SELECT id FROM regions WHERE LOWER(canonical_name)=LOWER(?)", (possible_name,)
    )
    if rows:
        return rows[0]["id"]

    # 2) fallback to alias table
    rows = _query_db(
        """
        SELECT r.id
        FROM region_aliases a
        JOIN regions r ON r.id = a.region_id
        WHERE LOWER(a.alias)=LOWER(?)
        """,
        (possible_name,),
    )
    if rows:
        return rows[0]["id"]

    raise ValueError(f"Region or alias '{possible_name}' not found in database")


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_all_region_names() -> List[str]:
    """Return the canonical names for all regions stored in the database."""
    rows = _query_db("SELECT canonical_name FROM regions ORDER BY canonical_name")
    return [r[0] for r in rows]


def list_aliases_for_region(region_name: str) -> List[str]:
    """Return every alias that refers to *region_name* (canonical input expected)."""
    region_id = _resolve_region_id(region_name)
    rows = _query_db(
        "SELECT alias FROM region_aliases WHERE region_id=? ORDER BY alias", (region_id,)
    )
    return [r[0] for r in rows]


def get_region_canonical_name(possible_name: str) -> str:
    """Resolve *possible_name* (canonical or alias) to the canonical region name."""
    region_id = _resolve_region_id(possible_name)
    rows = _query_db("SELECT canonical_name FROM regions WHERE id=?", (region_id,))
    return rows[0][0]


def get_latest_metric_value(region_name: str, metric_name: str) -> float:
    """Return the *latest* value of *metric_name* for *region_name*.

    "Latest" means the row with the greatest `as_of_date` (lexicographic) in
    the metrics table for the specified region and metric.
    """
    region_id = _resolve_region_id(region_name)
    rows = _query_db(
        """
        SELECT metric_value, as_of_date
        FROM metrics
        WHERE region_id=? AND metric_name=?
        ORDER BY as_of_date DESC
        LIMIT 1
        """,
        (region_id, metric_name),
    )
    if not rows:
        raise ValueError(
            f"No metric '{metric_name}' found for region '{region_name}' (id={region_id})"
        )
    return rows[0]["metric_value"]


def get_metric_history(region_name: str, metric_name: str) -> List[Tuple[str, float]]:
    """Return the full history of *metric_name* for *region_name* as (date, value) pairs, newest first."""
    region_id = _resolve_region_id(region_name)
    rows = _query_db(
        """
        SELECT as_of_date, metric_value
        FROM metrics
        WHERE region_id=? AND metric_name=?
        ORDER BY as_of_date DESC
        """,
        (region_id, metric_name),
    )
    return [(r["as_of_date"], r["metric_value"]) for r in rows]


def compute_percentage(part: float, whole: float, decimals: int = 0) -> str:
    """Convert *part* / *whole* into a percentage string.

    If *decimals* is 0 the value is rounded to the nearest whole number and a
    trailing percent sign is appended (e.g. "60%").  Otherwise a fixed number
    of decimal places is used.
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero when computing a percentage")
    pct = part / whole * 100
    if decimals == 0:
        return f"{round(pct)}%"
    return f"{pct:.{decimals}f}%"
