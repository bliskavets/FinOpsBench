"""tools_augmented.py – Extended toolset operating on the *augmented* synthetic_finance.db

Every public function in this module is meant to be callable by an external
agent.  None of them exposes raw SQL or the physical DB path; they all offer a
clean, human-readable abstraction layer.

The extended set purposely decomposes information retrieval into several small
steps so that answering a seemingly simple question (e.g. the average
operating profit for Space Systems 2014-2016) requires multiple hops:

1. Identify the correct business segment id via a fuzzy search helper.
2. Enumerate which fiscal years exist for that segment in the requested window.
3. For each year, inspect what metrics are stored (to avoid hard-coding
   “operating_profit”).  This also introduces potential distractions because
   many metrics will be listed.
4. Finally, request the specific metric value for the (segment, year) pair.

The module *also* contains a few extra convenience / decoy utilities that are
**not** needed for the correct solution but might look tempting to an agent
(e.g. `get_latest_backlog`).  This adds noise to the action space, making the
benchmark harder.
"""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# Location of the augmented SQLite database.  The generator script always
# writes to this filename in the current working directory.
_DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers – never exposed as tools
# ---------------------------------------------------------------------------

def _connect_read_only() -> sqlite3.Connection:
    """Return a *new* read-only SQLite connection to the synthetic DB."""

    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found – make sure the generator was run first."
        )

    # Enable immutable flag so accidental writes are impossible.
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def search_segment_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Return list of (segment_id, segment_name) whose name contains *keyword*.

    The search is case-insensitive and supports partial matches.  When no
    segment matches, the empty list is returned instead of raising.
    """

    kw = f"%{keyword.lower()}%"
    query = "SELECT id, name FROM segments WHERE lower(name) LIKE ? ORDER BY name"
    with _connect_read_only() as conn:
        rows = conn.execute(query, (kw,)).fetchall()
    return [(row[0], row[1]) for row in rows]


def list_years_for_segment(segment_id: int, start_year: int, end_year: int) -> List[int]:
    """List distinct fiscal years where *any* metric exists for *segment_id*.

    Only years in the inclusive [start_year, end_year] range are returned.
    Result is sorted ascending.  If none exist, an empty list is returned.
    """

    if start_year > end_year:
        raise ValueError("start_year must not be after end_year")

    query = (
        """
        SELECT DISTINCT y.fiscal_year
          FROM financial_metrics fm
          JOIN years y ON y.id = fm.year_id
         WHERE fm.segment_id = ?
           AND y.fiscal_year BETWEEN ? AND ?
         ORDER BY y.fiscal_year
        """
    )
    with _connect_read_only() as conn:
        rows = conn.execute(query, (segment_id, start_year, end_year)).fetchall()
    return [row[0] for row in rows]


def list_metrics_for_segment_year(segment_id: int, fiscal_year: int) -> List[str]:
    """Return all metric names recorded for *(segment_id, fiscal_year)*.

    Useful for an agent to discover that “operating_profit” is the relevant
    metric among many others.  Ordering is alphabetical for determinism.
    """

    query = (
        """
        SELECT DISTINCT fm.metric_name
          FROM financial_metrics fm
          JOIN years y ON y.id = fm.year_id
         WHERE fm.segment_id = ? AND y.fiscal_year = ?
         ORDER BY fm.metric_name
        """
    )
    with _connect_read_only() as conn:
        rows = conn.execute(query, (segment_id, fiscal_year)).fetchall()
    return [row[0] for row in rows]


def get_metric_value(segment_id: int, fiscal_year: int, metric_name: str) -> float:
    """Return the numeric *metric_value* for a given (segment_id, year, metric).

    Raises ValueError if no such triple exists.
    """

    query = (
        """
        SELECT fm.metric_value
          FROM financial_metrics fm
          JOIN years y ON y.id = fm.year_id
         WHERE fm.segment_id = ?
           AND y.fiscal_year = ?
           AND fm.metric_name = ?
        """
    )
    with _connect_read_only() as conn:
        row = conn.execute(query, (segment_id, fiscal_year, metric_name)).fetchone()

    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' for segment_id={segment_id} in year {fiscal_year} not found."
        )
    return row[0]


# ---------------------------------------------------------------------------
# Extra / decoy utilities (not required for correct answer)
# ---------------------------------------------------------------------------

def get_latest_backlog(segment_name: str) -> float:
    """Return backlog_end_year value for the *most recent* year available.

    This function looks convenient yet is irrelevant to the target question.
    """

    query = (
        """
        SELECT fm.metric_value, y.fiscal_year
          FROM segments s
          JOIN financial_metrics fm ON fm.segment_id = s.id
          JOIN years y            ON y.id  = fm.year_id
         WHERE lower(s.name) = lower(?)
           AND fm.metric_name = 'backlog_end_year'
         ORDER BY y.fiscal_year DESC
         LIMIT 1
        """
    )
    with _connect_read_only() as conn:
        row = conn.execute(query, (segment_name,)).fetchone()
    if row is None:
        raise ValueError(f"No backlog data for segment '{segment_name}'.")
    return row[0]


def random_finance_quote() -> str:
    """Return a random (irrelevant) corporate-finance quote."""
    quotes = [
        "Cash is king, but leverage is queen and she wears the pants.",
        "Earnings may whisper, but free cash flow screams.",
        "In God we trust; all others must bring data.",
        "The market can stay irrational longer than you can stay solvent.",
    ]
    return random.choice(quotes)
