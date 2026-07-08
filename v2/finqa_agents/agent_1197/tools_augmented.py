import os
import sqlite3
from typing import List, Tuple, Dict, Optional

"""
Augmented toolset for interacting with the synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The tools are intentionally higher-level abstractions on top of the underlying
SQL schema so that an agent cannot run arbitrary SQL.  Some of them are
strictly necessary to reach the correct answer, while others merely provide
plausible (but ultimately irrelevant) information so that planning requires
careful selection.
"""

DB_PATH = os.environ.get("FIN_DB_PATH", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_ro_conn() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    uri = f"file:{DB_PATH}?mode=ro"
    try:
        return sqlite3.connect(uri, uri=True)
    except sqlite3.OperationalError:
        # Fallback to normal connection if read-only URI not supported in env
        return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple = ()):
    conn = _get_ro_conn()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = _get_ro_conn()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are visible to the agent
# ---------------------------------------------------------------------------

def list_available_states(country_code: str = "US") -> List[str]:
    """Return alphabetically-sorted list of state names for a given country."""
    rows = _fetch_all(
        """
        SELECT name FROM states WHERE country_code = ? ORDER BY lower(name)
        """,
        (country_code,),
    )
    return [r[0] for r in rows]


def get_all_state_tax_windows(state_name: str) -> List[Tuple[int, int, bool]]:
    """
    Retrieve *every* tax examination window recorded for a state.

    Returns
    -------
    List of tuples in the form ``(start_year, end_year, is_current)`` where
    ``is_current`` is a boolean flag (True => the window is presently open).
    """
    rows = _fetch_all(
        """
        SELECT tw.start_year, tw.end_year, tw.is_current
          FROM tax_windows tw
          JOIN states s ON s.id = tw.state_id
         WHERE lower(s.name) = lower(?) AND tw.jurisdiction_level = 'state'
        """,
        (state_name,),
    )
    # Convert 0/1 integers to Python bools for the agent’s convenience
    return [(r[0], r[1], bool(r[2])) for r in rows]


def filter_current_windows(windows: List[Tuple[int, int, bool]]) -> List[Tuple[int, int]]:
    """
    Given a list of ``(start_year, end_year, is_current)`` tuples, return only
    those windows that are still open (``is_current`` is True), stripping the
    flag in the output so each tuple is just ``(start_year, end_year)``.
    """
    return [(s, e) for (s, e, flag) in windows if flag]


def get_current_state_tax_window(state_name: str) -> Optional[Dict[str, int]]:
    """
    Convenience wrapper that returns the *first* current window for a state, if
    one exists, as a dict with keys ``start_year`` and ``end_year``.  If the
    state has multiple current windows, the one with the earliest
    ``start_year`` is returned.  If none exist, ``None`` is returned.
    """
    rows = _fetch_all(
        """
        SELECT tw.start_year, tw.end_year
          FROM tax_windows tw
          JOIN states s ON s.id = tw.state_id
         WHERE lower(s.name) = lower(?)
           AND tw.jurisdiction_level = 'state'
           AND tw.is_current = 1
         ORDER BY tw.start_year
        """,
        (state_name,),
    )
    if not rows:
        return None
    start_year, end_year = rows[0]
    return {"start_year": start_year, "end_year": end_year}


def get_examination_events(state_name: str, event_type: Optional[str] = None) -> List[Tuple[str, str]]:
    """
    Fetch a chronological list of event_type / event_date pairs for a given
    state.  If *event_type* is provided, results are filtered by that type.

    Notes
    -----
    This function is **not** required for answering the question about the
    duration of Mississippi’s tax examination window; it exists largely to add
    breadth to the available toolset.
    """
    params = [state_name]
    extra_filter = ""
    if event_type:
        extra_filter = "AND lower(ee.event_type) = lower(?)"
        params.append(event_type)

    rows = _fetch_all(
        f"""
        SELECT ee.event_type, ee.event_date
          FROM examination_events ee
          JOIN tax_windows tw ON tw.id = ee.tax_window_id
          JOIN states s ON s.id = tw.state_id
         WHERE lower(s.name) = lower(?) {extra_filter}
         ORDER BY ee.event_date
        """,
        tuple(params),
    )
    return [(r[0], r[1]) for r in rows]


def calculate_year_span(start_year: int, end_year: int) -> int:
    """
    Compute the span *in years* of a tax examination window.  The calculation
    mirrors the definition found in the financial footnote: ``span = end -
    start``.  For example, a window of 2009-2012 yields 3.
    """
    if end_year < start_year:
        raise ValueError("end_year must not precede start_year")
    return end_year - start_year
