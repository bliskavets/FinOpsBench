"""tools_augmented.py
---------------------------------
Toolbox for the augmented synthetic finance database (synthetic_finance.db).
The goal is to expose a handful of narrowly-scoped utilities that an agent can
compose in multiple steps to obtain the answer while being surrounded by extra
(distracting) functionality.

Design considerations
=====================
1.  Two-hop retrieval path
    The operating-profit figure needed for the answer is not returned directly.
    An agent must first translate a business-segment *name* into its internal
    numeric identifier and then request the annual metric via that identifier.

2.  Decoy / distraction tools
    Several additional tools expose quarterly data or unrelated metrics so that
    a tool-selection policy that merely looks for keywords could be led astray.

3.  Pure-Python helper tools (no database access)
    – calculate_growth_rate()
    – format_percentage()

Only read-only connections are opened and are automatically closed via the
context-manager pattern.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _connect_readonly(db_path: Path = _DB_PATH):
    """Open the SQLite DB in immutable, read-only mode."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Run synthetic_db_generator_augmented.py first."
        )
    # immutable=1 enforces read-only semantics
    return sqlite3.connect(f"file:{db_path}?immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Primary tools (needed for the correct plan)
# ---------------------------------------------------------------------------

def get_segment_identifier(segment_name: str) -> int:
    """Return the unique numeric identifier for a given business segment name.

    Example
    -------
    >>> get_segment_identifier("Aeronautics")
    1
    """
    with _connect_readonly() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM segments WHERE name = ?;", (segment_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown business segment '{segment_name}'.")
        return int(row[0])


def get_annual_operating_profit_by_id(segment_id: int, year: int) -> float:
    """Fetch the annual operating-profit figure (in millions USD).

    Parameters
    ----------
    segment_id : int
        Primary-key value from the *segments* table.
    year : int
        Fiscal year of interest.
    """
    with _connect_readonly() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT operating_profit
            FROM annual_financials
            WHERE segment_id = ? AND fiscal_year = ?;
            """,
            (segment_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No operating-profit data for segment_id={segment_id} in {year}."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Secondary / decoy tools (not required but visible to the agent)
# ---------------------------------------------------------------------------

def list_all_segment_names() -> List[str]:
    """Return a sorted list of every business-segment name in the database."""
    with _connect_readonly() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM segments ORDER BY name;")
        return [r[0] for r in cur.fetchall()]


def sum_quarterly_operating_profit(segment_id: int, year: int) -> float:
    """Aggregate quarterly operating-profit rows to an annual total.

    This produces the same numeric total as *annual_financials* but via a
    noisier path.  It is *not* used by the authoritative solution but offers a
    tempting alternative route for an agent.
    """
    with _connect_readonly() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(value)
            FROM quarterly_financials
            WHERE segment_id = ? AND fiscal_year = ? AND metric = 'operating_profit';
            """,
            (segment_id, year),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(
                f"No quarterly operating-profit rows for segment_id={segment_id} in {year}."
            )
        return float(row[0])


def get_annual_net_sales(segment_id: int, year: int) -> float:
    """Accessor for annual *net sales* (decoy metric)."""
    with _connect_readonly() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT net_sales FROM annual_financials WHERE segment_id = ? AND fiscal_year = ?;",
            (segment_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No net-sales data for segment_id={segment_id} in {year}."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Pure-Python helper utilities
# ---------------------------------------------------------------------------

def calculate_growth_rate(current: float, previous: float) -> float:
    """Percentage change between two values."""
    if previous == 0:
        raise ZeroDivisionError("Previous period value is zero; growth rate undefined.")
    return (current - previous) / previous * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with a fixed number of decimals."""
    return f"{value:.{decimals}f}%"