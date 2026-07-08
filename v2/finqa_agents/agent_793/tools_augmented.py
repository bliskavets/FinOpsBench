import sqlite3
from typing import List, Tuple, Optional

"""
This file exposes **higher-level helper functions** ("tools") that agents can call
instead of touching the SQLite database directly.  Each tool is purposely
limited in scope so that an agent must combine *multiple* calls to reach the
final answer.  The underlying database structure corresponds to the one
created by `synthetic_db_generator_augmented.py`.

Relationship recap
==================
securities ──< redemption_events ──< redemption_metrics

For the task at hand (total cash cost of the 2012-12-10 Series M redemption),
the agent will need *at least* the following reasoning chain:

1. Identify preferred-stock series that PNC has outstanding.
2. Focus on "Series M Preferred Stock".
3. Enumerate all redemption events for that security.
4. Pick the event whose description indicates a **full** redemption on
   2012-12-10.
5. Retrieve the separate metrics `shares` and `price_per_share` for the chosen
   event.
6. Multiply the two numbers.
"""

_DB_PATH = "synthetic_finance.db"  # the default location used by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _open_conn(db_path: str = _DB_PATH):
    """Open the SQLite DB in *read-only* mode so tools cannot mutate data."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Tool 1: Discover preferred-stock series
# ---------------------------------------------------------------------------

def list_preferred_stock_series() -> List[str]:
    """
    Return the names of all securities that are categorised as "Preferred Stock".
    Example return value:
        ["Series M Preferred Stock", "Series N Preferred Stock", ...]
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT name
            FROM securities
            WHERE category = 'Preferred Stock'
            ORDER BY name;
            """
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2: List redemption events for a given security
# ---------------------------------------------------------------------------

def list_redemption_events_for_security(security_name: str) -> List[Tuple[str, str]]:
    """
    Return every redemption event for the specified security.

    Parameters
    ----------
    security_name : str
        The *exact* name of the security (e.g. "Series M Preferred Stock").

    Returns
    -------
    List[Tuple[str, str]]
        A list of (action_date, description) pairs, sorted by date
        ascending (ISO-8601 `YYYY-MM-DD`).
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT re.action_date, re.description
            FROM redemption_events AS re
            JOIN securities  AS s ON s.id = re.security_id
            WHERE s.name = ?
            ORDER BY re.action_date ASC;
            """,
            (security_name,),
        )
        return [(row[0], row[1]) for row in cur.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 3: Retrieve a specific metric value
# ---------------------------------------------------------------------------

def get_event_metric_value(security_name: str, action_date: str, metric_name: str) -> Optional[int]:
    """
    Fetch a single *integer* metric (e.g. "shares", "price_per_share") for the
    redemption event that matches `security_name` *and* `action_date`.

    Returns `None` if the metric does not exist.
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rm.metric_value
            FROM redemption_metrics AS rm
            JOIN redemption_events  AS re ON re.id = rm.redemption_id
            JOIN securities        AS s  ON s.id  = re.security_id
            WHERE s.name = ?
              AND re.action_date = ?
              AND rm.metric_name = ?
            LIMIT 1;
            """,
            (security_name, action_date, metric_name),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 4: A simple multiplier utility (kept separate to enforce a two-hop path)
# ---------------------------------------------------------------------------

def multiply_numbers(a: int, b: int) -> int:
    """Return the arithmetic product of two integers."""
    return a * b
