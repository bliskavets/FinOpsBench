"""tools_augmented.py
----------------------------------------------------------------------
High-level helper functions ("tools") that an autonomous agent can call
in order to reason over the *augmented* synthetic_finance.db database
that is produced by `synthetic_db_generator_augmented.py`.

The underlying schema (see generator for full details):
    distributions(id, name)
    services(id, name, distribution_id, launch_year)
    regions(id, name)
    service_regions(id, service_id, region_id)
    subscriber_metrics(id, service_id, metric_date, subscribers_mln)

Design goals for this tool layer
--------------------------------
1.  NO raw SQL access is exposed.  Each function is purposely narrow.
2.  Multiple hops are necessary to obtain the final answer.  For
    instance, the subscriber figure is *not* directly returned together
    with the service list; one has to first fetch service IDs, then look
    up the latest metric.
3.  A few decoy / trap tools are provided (e.g. region-related helpers)
    that are irrelevant for the target question yet perfectly valid.
----------------------------------------------------------------------
"""
from __future__ import annotations

import datetime as _dt
import sqlite3 as _sqlite
from pathlib import Path as _Path
from typing import Dict, List, Tuple

# -------------------------------------------------------------------
# Configuration / constants
# -------------------------------------------------------------------
_DB_PATH: _Path = _Path("synthetic_finance.db")

# -------------------------------------------------------------------
# Internal helpers
# -------------------------------------------------------------------

def _get_conn() -> _sqlite.Connection:
    """Return a *new* read-only sqlite3 connection to the database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Run the DB generator first."
        )
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return _sqlite.connect(uri, uri=True)


def _latest_metric_date(conn: _sqlite.Connection) -> str:
    """Return the most recent metric_date present in subscriber_metrics."""
    cur = conn.execute("SELECT MAX(metric_date) FROM subscriber_metrics")
    (max_date,) = cur.fetchone()
    return max_date  # ISO string (YYYY-MM-DD)


# -------------------------------------------------------------------
# Public tool functions
# -------------------------------------------------------------------

def list_distribution_types() -> List[str]:
    """Return *all* distribution types available in the DB (e.g. 'pay')."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT name FROM distributions")
        return [row[0] for row in cur.fetchall()]


def find_services_by_distribution(distribution_type: str) -> List[int]:
    """Return **service IDs** that belong to a given distribution type.

    Parameters
    ----------
    distribution_type : str
        Case-insensitive match against `distributions.name` (e.g. "pay").

    Returns
    -------
    List[int]
        A list of *service_id* integers (may be empty if no match).
    """
    q = (
        """
        SELECT s.id
        FROM services AS s
        JOIN distributions AS d ON d.id = s.distribution_id
        WHERE LOWER(d.name) = LOWER(?)
        """
    )
    with _get_conn() as conn:
        cur = conn.execute(q, (distribution_type,))
        return [row[0] for row in cur.fetchall()]


def get_service_name(service_id: int) -> str:
    """Return the *name* for a service given its ID."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT name FROM services WHERE id = ?", (service_id,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Service ID {service_id} not found.")
    return row[0]


def get_latest_subscribers(service_id: int) -> int:
    """Return the most recent `subscribers_mln` metric for a service.

    Internally this first determines the maximum metric_date available
    in the *global* table so agents need not handle date logic.
    """
    with _get_conn() as conn:
        latest_date = _latest_metric_date(conn)
        cur = conn.execute(
            """
            SELECT subscribers_mln
            FROM subscriber_metrics
            WHERE service_id = ? AND metric_date = ?
            """,
            (service_id, latest_date),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No subscriber metric for service_id={service_id} on date {latest_date}."
        )
    return int(row[0])


def get_regions_for_service(service_id: int) -> List[str]:
    """Return region names linked to a service (mostly a distraction)."""
    q = (
        """
        SELECT r.name
        FROM regions AS r
        JOIN service_regions AS sr ON sr.region_id = r.id
        WHERE sr.service_id = ?
        """
    )
    with _get_conn() as conn:
        cur = conn.execute(q, (service_id,))
        return [row[0] for row in cur.fetchall()]


def sum_subscribers(service_ids: List[int]) -> int:
    """Return the combined subscriber total (in millions) for all IDs."""
    total = 0
    for sid in service_ids:
        total += get_latest_subscribers(sid)
    return total


# -------------------------------------------------------------------
# Tool registry for quick discovery by certain agent frameworks
# -------------------------------------------------------------------
TOOLS: Dict[str, object] = {
    "list_distribution_types": list_distribution_types,
    "find_services_by_distribution": find_services_by_distribution,
    "get_service_name": get_service_name,
    "get_latest_subscribers": get_latest_subscribers,
    "get_regions_for_service": get_regions_for_service,  # decoy
    "sum_subscribers": sum_subscribers,
}

__all__ = list(TOOLS.keys())
