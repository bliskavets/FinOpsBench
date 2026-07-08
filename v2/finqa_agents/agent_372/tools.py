import sqlite3
from typing import List, Union, Dict
import os

# All tools will open the same SQLite database that is produced by synthetic_db_generator.py
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT query and return all rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def list_instruments_on_date(date_iso: str) -> List[str]:
    """
    Return a list with the names of all market-risk-sensitive instruments that have
    a recorded fair-value impact on the given ISO date (YYYY-MM-DD).

    For example, calling `list_instruments_on_date("2006-05-28")` will return a
    list like `["interest rate instruments", "foreign currency instruments", ...]`.
    """
    rows = _fetchall(
        """
        SELECT DISTINCT instrument
          FROM fair_value_impacts
         WHERE impact_date = ?
        ORDER BY instrument
        """,
        (date_iso,),
    )
    return [r[0] for r in rows]


def get_fair_value_impact(instrument: str, date_iso: str) -> Union[float, None]:
    """
    Return the fair-value impact in millions for the specified instrument on the
    given ISO date (YYYY-MM-DD).

    If the instrument has no entry on that date, the function returns `None`.
    """
    rows = _fetchall(
        """
        SELECT impact_millions
          FROM fair_value_impacts
         WHERE instrument = ?
           AND impact_date = ?
        """,
        (instrument, date_iso),
    )
    if not rows:
        return None
    # There should be only one entry per instrument/date in this synthetic DB.
    return rows[0][0]


def get_average_impact_for_instrument(instrument: str, year: int) -> Union[float, None]:
    """
    Return the arithmetic average fair-value impact (in millions) recorded for
    the specified instrument during the given calendar year. This tool is *not*
    needed to answer the current question, but its presence encourages a multi-
    hop reasoning path and introduces a potential distraction.
    """
    start_date = f"{year}-01-01"
    end_date = f"{year}-12-31"
    rows = _fetchall(
        """
        SELECT AVG(impact_millions)
          FROM fair_value_impacts
         WHERE instrument = ?
           AND impact_date BETWEEN ? AND ?
        """,
        (instrument, start_date, end_date),
    )
    avg_val = rows[0][0]
    return avg_val if avg_val is not None else None
