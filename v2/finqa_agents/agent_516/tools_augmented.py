import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional

"""
A richer set of *read-only* helper functions ("tools") that expose—at a higher
semantic level—the information stored in ``synthetic_finance.db`` built by
``synthetic_db_generator_augmented.py``.

The public API is intentionally more granular than in the minimal version in
order to force multi-hop reasoning.  None of the tools return the final answer
outright; they provide building blocks that, when combined, allow an agent to
arrive at the correct solution.
"""

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (not a tool)
# ---------------------------------------------------------------------------

def _ro_conn(db_path: Path = _DB_PATH) -> sqlite3.Connection:
    """Open the SQLite database in *read-only* mode so that callers cannot
    mutate state."""
    uri = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# TOOL 01
# ---------------------------------------------------------------------------

def list_active_facilities() -> List[str]:
    """Return the canonical names of **active** credit facilities.  Facilities
    flagged as ``is_active = 0`` are filtered out so that noise data inserted
    into the augmented DB does not surface here.

    Example:
        >>> list_active_facilities()
        ['Syndicated Letter of Credit Facility',
         'Revolving Credit/LOC Facility',
         'Bilateral Letter of Credit Facility',
         'Funds at Lloyds Capital Facilities']
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            "SELECT name FROM facilities WHERE is_active = 1 ORDER BY id;"
        )
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# TOOL 02
# ---------------------------------------------------------------------------

def list_all_facilities() -> List[str]:
    """Return **all** facility names, active or inactive.  Primarily a distraction
    for less-careful agents, though still useful for exhaustive exploration."""
    with _ro_conn() as conn:
        cur = conn.execute("SELECT name FROM facilities ORDER BY id;")
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# TOOL 03
# ---------------------------------------------------------------------------

def get_aliases_for_facility(facility_name: str) -> List[str]:
    """Return the list of known aliases for the given facility.  This helper is
    *not* needed for the gold solution but provides additional paths and noise
    for the agent to explore."""
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT a.alias
              FROM facility_aliases AS a
              JOIN facilities        AS f ON f.id = a.facility_id
             WHERE LOWER(f.name) = LOWER(?)
            ORDER BY a.id;
            """,
            (facility_name,),
        )
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# TOOL 04
# ---------------------------------------------------------------------------

def get_latest_metric_for_facility(
    facility_name: str,
    metric: str = "credit_limit",
) -> float:
    """Return the **latest** value of the requested *metric* for the specified
    facility.  Metrics are stored in ``facility_limits`` with an ``as_of_date``
    column.  The "latest" snapshot is the row with the maximal ISO date.

    Args:
        facility_name: Canonical facility name (case-insensitive).
        metric: Either ``credit_limit`` or ``usage``.  Defaults to
                ``credit_limit`` as that is relevant to the question.
    """
    metric = metric.lower().strip()
    if metric not in {"credit_limit", "usage"}:
        raise ValueError("metric must be 'credit_limit' or 'usage'")

    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT fl.amount
              FROM facility_limits AS fl
              JOIN facilities     AS f ON f.id = fl.facility_id
             WHERE LOWER(f.name) = LOWER(?)
               AND LOWER(fl.metric) = ?
             ORDER BY fl.as_of_date DESC
             LIMIT 1;
            """,
            (facility_name, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No metric '{metric}' found for facility {facility_name}")
        return float(row[0])

# ---------------------------------------------------------------------------
# TOOL 05
# ---------------------------------------------------------------------------

def get_latest_metric_for_multiple(
    facility_names: List[str],
    metric: str = "credit_limit",
) -> List[Tuple[str, float]]:
    """Batch helper: fetch the latest *metric* for each facility in
    ``facility_names``.  Returns a list of ``(facility_name, amount)`` tuples in
    the same order as the input list.

    This tool exists so that an agent may avoid N separate calls to
    ``get_latest_metric_for_facility`` but is **not** strictly required for the
    official answer path.
    """
    results: List[Tuple[str, float]] = []
    for name in facility_names:
        amt = get_latest_metric_for_facility(name, metric=metric)
        results.append((name, amt))
    return results

# ---------------------------------------------------------------------------
# TOOL 06 (noise / distraction)
# ---------------------------------------------------------------------------

def get_covenant_snapshot(snapshot_date: str) -> Dict[str, Any]:
    """Return the covenant metrics (net worth and debt-to-cap ratio) for a given
    date.  The function is unrelated to the question but provides plausible
    financial-analysis helpers that can mislead naïve strategies.

    Args:
        snapshot_date: ISO date string (e.g. ``"2011-12-31"``).
    """
    try:
        datetime.fromisoformat(snapshot_date)
    except ValueError:
        raise ValueError("snapshot_date must be in ISO format YYYY-MM-DD")

    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT net_worth, debt_to_cap
              FROM covenant_snapshots
             WHERE snapshot_date = ?
            """,
            (snapshot_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No covenant snapshot found for {snapshot_date}")
        return {"snapshot_date": snapshot_date, "net_worth": row[0], "debt_to_cap": row[1]}

# ---------------------------------------------------------------------------
# TOOL 07 (very high-level convenience, *could* be used by agent)
# ---------------------------------------------------------------------------

def compute_total_credit_limit(active_only: bool = True) -> float:
    """Return the sum of *credit limits* across facilities.

    Args:
        active_only: If ``True`` (default) include only facilities where
                     ``is_active = 1``.  If ``False`` sum over every facility.
    """
    query = (
        """
        SELECT SUM(fl.amount) AS total
          FROM facility_limits AS fl
          JOIN facilities     AS f ON f.id = fl.facility_id
         WHERE LOWER(fl.metric) = 'credit_limit'
        """
        + (" AND f.is_active = 1" if active_only else "")
        + " ;"
    )

    with _ro_conn() as conn:
        cur = conn.execute(query)
        total, = cur.fetchone()
        return float(total or 0.0)

# ---------------------------------------------------------------------------
# Re-export list of publicly available callables (helps automatic discovery)
# ---------------------------------------------------------------------------

__all__ = [
    "list_active_facilities",
    "list_all_facilities",
    "get_aliases_for_facility",
    "get_latest_metric_for_facility",
    "get_latest_metric_for_multiple",
    "get_covenant_snapshot",
    "compute_total_credit_limit",
]