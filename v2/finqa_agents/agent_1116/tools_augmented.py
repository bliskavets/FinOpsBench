"""tools_augmented.py

A richer collection of helper functions ("tools") that operate on the *augmented*
SQLite database built by `synthetic_db_generator_augmented.py`.

Design goals
------------
1.  Granular access – the agent must combine **multiple** tools to answer the
    target question (freight-revenue-per-route-mile for Union Pacific, 2009).
2.  Noise – a few extra utilities expose information that is *irrelevant* to the
    final answer, making tool-selection non-trivial.
3.  Safety – all SQL access is sandboxed via a private context-managed helper so
    that the agent cannot run arbitrary queries.
"""

from __future__ import annotations

import contextlib
import sqlite3
from pathlib import Path
from typing import Iterable, List, Tuple

# ---------------------------------------------------------------------------
# Internal DB helper – **not** exposed to agents
# ---------------------------------------------------------------------------

@contextlib.contextmanager
def _connect(db_path: Path | None = None):  # noqa: D401
    """Yield a SQLite *cursor* to the finance database and commit on exit."""
    final = db_path or Path("synthetic_finance.db")
    conn = sqlite3.connect(final)
    try:
        yield conn.cursor()
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools – can be imported and called by an LLM agent
# ---------------------------------------------------------------------------

def list_commodity_revenues(company_name: str, year: int) -> List[Tuple[str, int]]:
    """Return (commodity, revenue_in_millions) for *company* and *year*.

    The figures come straight from the *CommodityRevenues* table and are **not**
    aggregated – an agent must perform the SUM itself (or call another helper).
    """
    sql = (
        """
        SELECT commodity, revenue_millions
          FROM CommodityRevenues AS cr
          JOIN Companies          AS c  ON c.id = cr.company_id
         WHERE c.name = ? AND cr.year = ?
        """
    )
    with _connect() as cur:
        cur.execute(sql, (company_name, year))
        rows = cur.fetchall()
    return [(str(commodity), int(rev)) for commodity, rev in rows]


def list_route_miles_by_segment(company_name: str, year: int) -> List[Tuple[str, int]]:
    """Return (segment_name, route_miles) for *company* and *year*.

    The miles are stored per operating segment in the *RouteMiles* table.  No
    aggregation happens here; callers can sum over the returned list.
    """
    sql = (
        """
        SELECT s.name, rm.miles
          FROM RouteMiles AS rm
          JOIN Companies        AS c ON c.id = rm.company_id
          JOIN Segments         AS s ON s.id = rm.segment_id
         WHERE c.name = ? AND rm.year = ?
        """
    )
    with _connect() as cur:
        cur.execute(sql, (company_name, year))
        rows = cur.fetchall()
    return [(str(segment), int(miles)) for segment, miles in rows]


def sum_numbers(numbers: Iterable[int]) -> int:
    """Utility that returns the arithmetic SUM of a collection of integers.

    This seemingly trivial helper encourages agents to chain calls (get a list
    → plug it into *sum_numbers* → feed result elsewhere) instead of performing
    the addition purely in their internal scratch-pad.
    """
    return int(sum(numbers))


def millions_to_dollars(amount_millions: int) -> int:
    """Convert a monetary figure expressed in *millions* of USD to plain USD."""
    return amount_millions * 1_000_000


# ---------------------------------------------------------------------------
# Distractor / noise helpers (not needed for the correct answer)
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the names of all rail companies present in the database."""
    with _connect() as cur:
        cur.execute("SELECT name FROM Companies ORDER BY name;")
        return [str(row[0]) for row in cur.fetchall()]


def get_operating_income(company_name: str, year: int) -> int:
    """A stub that *always* raises – included purely as a red herring.

    Agents may be tempted to confuse operating income with freight revenue.
    """
    raise NotImplementedError("Operating-income data not available in this DB.")
