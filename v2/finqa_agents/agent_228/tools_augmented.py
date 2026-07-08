"""tools_augmented.py
--------------------------------------------------
Public tool-set for the *augmented* synthetic finance database that was
created via `synthetic_db_generator_augmented.py`.

The goal is to expose a collection of narrowly-scoped helper functions that
an autonomous agent can chain together in order to compute answers about
corporate tax rates.  No function provides the final answer outright; an
agent will need to combine calls (i.e. multi-hop reasoning) to reach a
solution.

Design notes
~~~~~~~~~~~~
1.  Tax data live in several tables:
        • statutory_rates          (jurisdiction-level statutory rates)
        • segments / effective_rates  (segment-level effective rates)
        • tax_adjustments          (one-off items, mostly distraction)

2.  The *useful* path to the target answer (17.2%) is:
        a) agent looks up the segment name "international" to obtain its
           `segment_id` (via list_segments → get_segment_id).
        b) agent fetches the effective rate for 2017 & that segment.
        c) agent discovers that jurisdiction "global" exists for 2017 and
           retrieves its statutory rate.
        d) agent subtracts the two values to produce 17.2%.

3.  Several extra tools are provided that return irrelevant or only
    partially-relevant information to increase the search space and make the
    environment more challenging.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"

###############################
# Internal helper utilities   #
###############################

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run a query expected to return a single row; return that row or None."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################
# Publicly-exposed TOOLS      #
###############################

# ----- Segment-related tools -----

def list_segments() -> List[str]:
    """Return the names of all operating segments present in the DB."""
    rows = _fetch_all("SELECT name FROM segments ORDER BY name;")
    return [r[0] for r in rows]


def get_segment_id(segment_name: str) -> int:
    """Translate a human-readable segment name into its internal segment_id.

    Example:
        >>> get_segment_id("international")
        1
    """
    row = _fetch_one(
        "SELECT segment_id FROM segments WHERE name = ?;", (segment_name,)
    )
    if row is None:
        raise ValueError(f"Segment '{segment_name}' not found in DB.")
    return row[0]


# ----- Effective tax rate tools -----

def get_effective_tax_rate(year: int, segment_name: str) -> float:
    """Fetch the effective tax rate for a given fiscal *year* and *segment*.

    The caller supplies the *name* of the segment; the function resolves the
    corresponding `segment_id`, then looks up the rate.
    """
    seg_id = get_segment_id(segment_name)
    row = _fetch_one(
        """
        SELECT rate
        FROM   effective_rates
        WHERE  year = ? AND segment_id = ?;
        """,
        (year, seg_id),
    )
    if row is None:
        raise ValueError(
            f"No effective tax rate for segment '{segment_name}' in {year}."
        )
    return row[0]


# ----- Statutory tax rate tools -----

def list_jurisdictions_for_year(year: int) -> List[str]:
    """Return all jurisdictions that have statutory rates recorded for *year*."""
    rows = _fetch_all(
        "SELECT jurisdiction FROM statutory_rates WHERE year = ? ORDER BY jurisdiction;",
        (year,),
    )
    return [r[0] for r in rows]


def get_statutory_tax_rate(year: int, jurisdiction: str) -> float:
    """Return the statutory tax rate for a specific `jurisdiction` and `year`."""
    row = _fetch_one(
        "SELECT rate FROM statutory_rates WHERE year = ? AND jurisdiction = ?;",
        (year, jurisdiction),
    )
    if row is None:
        raise ValueError(
            f"No statutory rate for jurisdiction '{jurisdiction}' in {year}."
        )
    return row[0]


def get_global_statutory_tax_rate(year: int) -> float:
    """Convenience wrapper around `get_statutory_tax_rate` for 'global'."""
    return get_statutory_tax_rate(year, "global")


# ----- Distraction / supplementary tools -----

def list_tax_adjustments(year: int) -> List[Tuple[str, float]]:
    """Return (description, adjustment) tuples for one-off tax adjustments.

    These values are *not* required to compute the main answer but may be
    helpful for other tasks.
    """
    rows = _fetch_all(
        "SELECT description, adjustment FROM tax_adjustments WHERE year = ?;",
        (year,),
    )
    return [(r[0], r[1]) for r in rows]


def get_effective_tax_rate_overall(year: int) -> Optional[float]:
    """Return the 'overall' company-wide effective tax rate for a given year.

    This provides a tempting but ultimately incorrect shortcut for agents
    that fail to notice the question asks for the *international* segment.
    """
    try:
        return get_effective_tax_rate(year, "overall")
    except ValueError:
        return None
