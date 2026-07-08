import sqlite3
from typing import List, Dict, Optional

"""
Augmented tool-set for querying the synthetic finance database that was
created by ``synthetic_db_generator_augmented.py``.

The information required to determine the reduction of net income caused by
impairment charges for the period in question (Q2-2019 / 2018-11-25) is now
scattered over several tables (`brands`, `impairment_events`,
`reported_summaries`).  The helper functions below purposefully expose only
fragmented views on the data so that a reasoning agent must combine several of
them to arrive at the correct final figure (192.6).

Notes for future tool users:
• Monetary amounts are expressed in millions of USD.
• All dates are ISO-8601 strings (YYYY-MM-DD).
"""

DB_PATH = "synthetic_finance.db"  # default path used by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _execute(query: str, params: tuple = ()):  # pylint: disable=invalid-name
    """Execute a read-only SQL query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: tuple = ()):  # pylint: disable=invalid-name
    """Return first column of first row or ``None`` if no result."""
    rows = _execute(query, params)
    return rows[0][0] if rows else None

# ---------------------------------------------------------------------------
#            Public tools that an LLM-agent can invoke via name
# ---------------------------------------------------------------------------


def list_reporting_periods() -> List[str]:
    """Return every distinct reporting period available in the database."""
    query = "SELECT DISTINCT period FROM reported_summaries ORDER BY period;"
    rows = _execute(query)
    return [r[0] for r in rows]


def get_summary_for_period(period: str) -> Dict[str, float]:
    """Return the consolidated impairment summary for a given *period*.

    Example::
        get_summary_for_period("Q2-2019") -> {"total_impairment": 192.6}
    """
    query = "SELECT total_impairment FROM reported_summaries WHERE period = ?;"
    value = _fetch_one(query, (period,))
    return {"total_impairment": float(value)} if value is not None else {}


def list_event_dates() -> List[str]:
    """Return a chronologically sorted list of distinct event dates that have
    *non-zero* impairment charges.  This can help an agent to discover which
    date should be investigated further.
    """
    query = (
        "SELECT DISTINCT event_date FROM impairment_events "
        "WHERE impairment_charge > 0 ORDER BY event_date"
    )
    rows = _execute(query)
    return [r[0] for r in rows]


def list_brands_with_impairment_on_date(event_date: str) -> List[str]:
    """List every brand that recorded a *positive* impairment on the specified
    *event_date* (YYYY-MM-DD).
    """
    query = (
        "SELECT b.name FROM impairment_events e "
        "JOIN brands b ON b.id = e.brand_id "
        "WHERE e.event_date = ? AND e.impairment_charge > 0"
    )
    rows = _execute(query, (event_date,))
    return [r[0] for r in rows]


def get_impairment_for_brand_on_date(brand: str, event_date: str) -> float:
    """Return the impairment charge for *brand* on *event_date*.
    If no record exists, 0.0 is returned.
    """
    query = (
        "SELECT impairment_charge FROM impairment_events e "
        "JOIN brands b ON b.id = e.brand_id "
        "WHERE lower(b.name) = lower(?) AND e.event_date = ?;"
    )
    value = _fetch_one(query, (brand, event_date))
    return float(value) if value is not None else 0.0


def aggregate_impairment_on_date(event_date: str) -> float:
    """Compute the *total* impairment (sum of all brands) for a given date."""
    query = "SELECT SUM(impairment_charge) FROM impairment_events WHERE event_date = ?;"
    total = _fetch_one(query, (event_date,))
    return float(total) if total is not None else 0.0

# ---------------------------------------------------------------------------
# Potentially misleading convenience wrappers (included on purpose!)
# ---------------------------------------------------------------------------


def get_latest_impairment_for_brand(brand: str) -> float:
    """Return the most recent impairment charge for *brand* (could be zero!).

    WARNING: For some brands this may not correspond to the date relevant for
    the question being asked.  Agents should double-check the *event_date* if
    the timeline matters.
    """
    query = (
        "SELECT impairment_charge FROM impairment_events e "
        "JOIN brands b ON b.id = e.brand_id "
        "WHERE lower(b.name) = lower(?) "
        "ORDER BY e.event_date DESC LIMIT 1;"
    )
    value = _fetch_one(query, (brand,))
    return float(value) if value is not None else 0.0
