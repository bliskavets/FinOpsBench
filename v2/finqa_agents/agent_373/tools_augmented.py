import sqlite3
from functools import lru_cache
from typing import List, Union, Optional

"""tools_augmented.py
======================
A richer set of tools that operate on the augmented synthetic database produced
by `synthetic_db_generator_augmented.py`.
The schema is intentionally more complex than the one used in the initial
phase, therefore the tools expose fine-grained primitives so an agent must
compose several calls to arrive at the final answer.

Only a subset of these tools is strictly necessary to obtain the correct
answer, while the rest exist to increase the branching factor of the search
space.
"""

DB_PATH = "synthetic_finance.db"  # All tools expect the DB to be present here.


# ---------------------------------------------------------------------------
# Helper: cached connection so each tool call re-uses the same handle
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # handy dict-like access
    return conn


# ---------------------------------------------------------------------------
# TOOL 1 – Entity look-up
# ---------------------------------------------------------------------------

def get_entity_id(entity_name: str) -> int:
    """Return the internal `entities.id` for a given *exact* entity name.

    Parameters
    ----------
    entity_name : str
        Full legal name that appears in the SEC filing (case-insensitive).

    Returns
    -------
    int
        The primary-key identifier.
    """
    cur = _get_connection().cursor()
    cur.execute(
        "SELECT id FROM entities WHERE LOWER(name) = LOWER(?)\n        ",
        (entity_name.strip(),),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Entity '{entity_name}' not found in database.")
    return int(row["id"])


# ---------------------------------------------------------------------------
# TOOL 2 – Retrieve filings for a specific date
# ---------------------------------------------------------------------------

def get_filings_for_entity_on_date(entity_id: int, display_date: str) -> List[int]:
    """Return all filing IDs for `entity_id` that correspond to *display_date*.

    The augmented schema stores the human-readable date (e.g. "12/31/2014") in
    the `returns.display_date` column rather than the calendar table. We join
    via `filings.id = returns.filing_id` so only filings that actually have a
    cumulative-return disclosure are surfaced.

    Parameters
    ----------
    entity_id : int
    display_date : str
        Date in the original MM/DD/YYYY form used inside the 10-K graphs.

    Returns
    -------
    list[int]
        List of filing primary keys that contain a cumulative return figure for
        that date. The list can be empty if the metric is not disclosed.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT f.id
        FROM filings AS f
        JOIN returns AS r ON r.filing_id = f.id
        WHERE f.entity_id = ? AND r.display_date = ?
        """,
        (entity_id, display_date),
    )
    return [int(row["id"]) for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# TOOL 3 – Obtain cumulative return from a filing
# ---------------------------------------------------------------------------

def get_cumulative_return_from_filing(filing_id: int) -> float:
    """Fetch the numeric cumulative-return value disclosed in a specific filing.

    Raises if the filing does not have that metric (should not happen when
    using the previous tool, but the separation forces the agent to compose
    calls).
    """
    cur = _get_connection().cursor()
    cur.execute(
        "SELECT cumulative_return FROM returns WHERE filing_id = ?",
        (filing_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Filing ID {filing_id} does not provide a cumulative return value."
        )
    return float(row["cumulative_return"])


# ---------------------------------------------------------------------------
# TOOL 4 – (Noise) List entities that match a keyword
# ---------------------------------------------------------------------------

def search_entities(keyword: str, max_results: int = 10) -> List[str]:
    """Return up to *max_results* entity names that *contain* the keyword.

    This helper is *not* required to answer the question but may appear useful
    to a model that prefers keyword search over exact matches.
    """
    kw = f"%{keyword.lower()}%"
    cur = _get_connection().cursor()
    cur.execute(
        "SELECT name FROM entities WHERE LOWER(name) LIKE ? LIMIT ?",
        (kw, max_results),
    )
    return [row["name"] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# TOOL 5 – Math helper
# ---------------------------------------------------------------------------

def calculate_difference(minuend: Union[int, float], subtrahend: Union[int, float]) -> float:
    """Return *minuend − subtrahend* rounded to two decimals."""
    return round(float(minuend) - float(subtrahend), 2)


# ---------------------------------------------------------------------------
# TOOL 6 – Pretty formatter
# ---------------------------------------------------------------------------

def format_as_percentage(value: Union[int, float]) -> str:
    """Format numeric *value* as a percentage string with exactly two decimals."""
    return f"{float(value):.2f}%"


# ---------------------------------------------------------------------------
# TOOL 7 – (Noise) Fetch dividend information
# ---------------------------------------------------------------------------

def get_dividend(entity_name: str, display_date: str) -> Optional[float]:
    """Return the dividend (if any) announced for *entity_name* on *display_date*.

    Completely irrelevant for the target question, provided as distraction.
    Returns *None* if no record exists.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT d.dividend
        FROM dividends AS d
        JOIN entities AS e ON e.id = d.entity_id
        JOIN calendar AS c ON c.id = d.calendar_id
        WHERE LOWER(e.name) = LOWER(?) AND c.cal_date = date(?)
        """,
        (entity_name, display_date),
    )
    row = cur.fetchone()
    return float(row["dividend"]) if row else None


__all__ = [
    "get_entity_id",
    "get_filings_for_entity_on_date",
    "get_cumulative_return_from_filing",
    "search_entities",
    "calculate_difference",
    "format_as_percentage",
    "get_dividend",
]