import sqlite3
from pathlib import Path
from typing import List, Optional

"""
------------------------------------------------------------------------------
 tools_augmented.py – Abstractions over the *augmented* synthetic_finance.db
------------------------------------------------------------------------------
The underlying DB schema was purposely normalised into a small dimensional
model:

    years              (year_id PK, calendar_year)
    indicators         (indicator_id PK, name)
    indicator_values   (year_id, indicator_id, value, unit)

Direct SQL access is **NOT** exposed to the outside world – only the
functions below are visible for an LLM-based agent.  The set of tools was
designed so that recovering the required data takes several hops and therefore
requires planning.
------------------------------------------------------------------------------
"""

_DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _open_ro_connection():
    """Return a read-only sqlite3 connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------


def list_available_indicators() -> List[str]:
    """Return a list with the *names* of all financial indicators in the DB.

    This helper is mostly informational – an agent can inspect what kinds of
    series exist (e.g. RISK_FREE_RATE, GDP_GROWTH, …) before deciding what to
    query next.
    """
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM indicators ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_indicator_id(indicator_name: str) -> Optional[int]:
    """Return the *numeric* ID for a given indicator name, or None if absent."""
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT indicator_id FROM indicators WHERE name = ?;",
            (indicator_name,),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])


def get_indicator_value(year: int, indicator_id: int) -> Optional[float]:
    """Fetch the value for a <year, indicator_id> pair.

    Parameters
    ----------
    year : int
        The calendar year (e.g. 2010).
    indicator_id : int
        The primary-key of the indicator as returned by ``get_indicator_id``.

    Returns
    -------
    float | None
        The stored numeric value if present, otherwise ``None``.
    """
    with _open_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT v.value
            FROM indicator_values AS v
            JOIN years AS y   ON y.year_id = v.year_id
            WHERE y.calendar_year = ? AND v.indicator_id = ?;
            """,
            (year, indicator_id),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Generic maths helper – same semantics as in the basic tool set."""
    if old_value == 0:
        raise ValueError("Cannot compute percentage change when the base value is 0.")
    return (new_value - old_value) / old_value * 100
