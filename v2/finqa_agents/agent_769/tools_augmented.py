"""
Augmented toolset for the synthetic catastrophe–loss environment
================================================================
These helper functions sit **on top of** the augmented SQLite database
produced by `synthetic_db_generator_augmented.py`.  An AI agent is expected
to use them (and nothing lower-level) to reason about catastrophe events
and annual pre-tax losses.

The design purposefully offers multiple levels of abstraction, enabling
both *direct* and *indirect* routes to the final answer.  A well-designed
plan can therefore combine several tools in a multi-hop chain, whereas a
shallow plan that, for example, blindly sums *all* events will obtain an
incorrect result because of noise events we injected (``event_type_id = 2``).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers – *not* exported in __all__
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _open_connection():  # pragma: no cover
    """Return a read-only SQLite connection to the synthetic database."""
    db_uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    try:
        return sqlite3.connect(db_uri, uri=True)
    except sqlite3.OperationalError:  # Fallback for environments w/o URI mode
        return sqlite3.connect(str(_DB_PATH))


# ---------------------------------------------------------------------------
# Public tool functions – exported via __all__
# ---------------------------------------------------------------------------

def list_event_types() -> List[str]:
    """Return all available *event-type* names, sorted alphabetically."""
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM event_types ORDER BY name ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_event_type_id(type_name: str) -> int:
    """Return the primary-key ID that corresponds to ``type_name``.

    Raises ``ValueError`` if the requested type is absent.
    """
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM event_types WHERE name = ?;",
            (type_name,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown event type: {type_name!r}")
    return int(row[0])


def list_years_for_event_type(type_name: str) -> List[int]:
    """List distinct calendar years that contain *at least one* event of the
    requested ``type_name``.
    """
    type_id = get_event_type_id(type_name)
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT DISTINCT year FROM events WHERE event_type_id = ? ORDER BY year ASC;",
            (type_id,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_events_for_year_and_type(year: Union[int, str], type_name: str) -> List[Tuple[str, float]]:
    """Retrieve all event names and their gross losses for the given ``year`` and
    ``type_name``.

    Returns a list of ``(event_name, gross_loss_millions)`` tuples sorted by
    event name.
    """
    year = int(year)
    type_id = get_event_type_id(type_name)
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT event_name, gross_loss_millions
            FROM   events
            WHERE  year = ? AND event_type_id = ?
            ORDER  BY event_name ASC;
            """,
            (year, type_id),
        )
        rows = cur.fetchall()
    return [(name, float(loss)) for name, loss in rows]


def calculate_annual_loss_for_type(year: Union[int, str], type_name: str) -> float:
    """Compute the *total* gross loss (in millions) for all events in ``year`` that
    belong to ``type_name``.
    """
    year = int(year)
    type_id = get_event_type_id(type_name)
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(SUM(gross_loss_millions), 0)
            FROM   events
            WHERE  year = ? AND event_type_id = ?;
            """,
            (year, type_id),
        )
        (total,) = cur.fetchone()
    return float(total)


def get_pre_tax_annual_loss(year: Union[int, str]) -> float:
    """Fetch the *pre-tax* annual loss directly from the `annual_losses` table.

    This is a shortcut abstraction.  An agent may still choose to reconstruct
    the same figures by summing natural-catastrophe events via
    ``calculate_annual_loss_for_type``; however, this dedicated tool exists so
    that multiple solution paths are possible.
    """
    year = int(year)
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT pre_tax_loss_millions FROM annual_losses WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No annual loss data for year {year}.")
    return float(row[0])


def accumulate_losses_for_year_range(start_year: int, end_year: int, *, use_pre_tax_table: bool = True) -> float:
    """Accumulate catastrophe losses (in millions) between ``start_year`` and
    ``end_year`` *inclusive*.

    Parameters
    ----------
    start_year, end_year : int
        Boundaries of the period.
    use_pre_tax_table : bool, default ``True``
        If *True*, this tool takes the faster route through `annual_losses`.
        If *False*, it computes totals by summing natural-catastrophe events
        (multi-hop path).
    """
    if start_year > end_year:
        raise ValueError("start_year must not exceed end_year")

    total = 0.0
    if use_pre_tax_table:
        for yr in range(start_year, end_year + 1):
            total += get_pre_tax_annual_loss(yr)
    else:
        for yr in range(start_year, end_year + 1):
            total += calculate_annual_loss_for_type(yr, "Natural Catastrophe")
    return total


# ---------------------------------------------------------------------------
# Re-export public API
# ---------------------------------------------------------------------------
__all__ = [
    "list_event_types",
    "get_event_type_id",
    "list_years_for_event_type",
    "get_events_for_year_and_type",
    "calculate_annual_loss_for_type",
    "get_pre_tax_annual_loss",
    "accumulate_losses_for_year_range",
]
