import sqlite3
from pathlib import Path
from typing import List, Dict, Any

"""
This module exposes **higher-level data-access helpers ("tools")** that an autonomous
agent can invoke in order to reason over the *augmented* synthetic_finance.db
created in step-5.  Direct SQL access is encapsulated – an agent must rely on
these abstractions.

Guiding principles:
1. Provide enough expressive power for the required information path (NA share of
   Consumer Packaging 2015).
2. Offer additional functions that look useful yet are in fact irrelevant for
   solving the present question – a gentle distraction layer.
3. Keep signatures small & declarative so they can be called through a standard
   tool-calling interface.
"""

DB_FILE = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – NOT a public tool
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = ()) -> Any:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Requested data not found in the database")
    return rows[0][0]

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (to be discovered & orchestrated by the agent)  --------------
# ---------------------------------------------------------------------------

def list_all_segments() -> List[str]:
    """Return names of all business *segments* present in the database."""
    rows = _fetchall("SELECT segment_name FROM segments ORDER BY segment_name;")
    return [r[0] for r in rows]


def list_all_regions() -> List[str]:
    """Return human-readable names of geographic *regions*."""
    rows = _fetchall("SELECT region_name FROM regions ORDER BY region_name;")
    return [r[0] for r in rows]


def get_total_sales_for_segment(segment_name: str, year: int) -> float:
    """Return *total* net sales (USD millions) for the given segment & year.

    Example:  >>> get_total_sales_for_segment("Consumer Packaging", 2015) -> 2940.0
    """
    return float(
        _fetchone(
            """
            SELECT sts.total_sales_million
              FROM segment_total_sales AS sts
              JOIN segments            AS s ON s.segment_id = sts.segment_id
             WHERE s.segment_name = ?
               AND sts.year = ?;
            """,
            (segment_name, year),
        )
    )


def get_segment_region_sales(segment_name: str, region_name: str, year: int) -> float:
    """Return net sales (USD millions) for *segment* **within** a specific *region* and *year*.

    Example:
        >>> get_segment_region_sales("Consumer Packaging", "North America", 2015)
        1900.0
    """
    return float(
        _fetchone(
            """
            SELECT srs.sales_million
              FROM segment_region_sales AS srs
              JOIN segments            AS s ON s.segment_id  = srs.segment_id
              JOIN regions             AS r ON r.region_id   = srs.region_id
             WHERE s.segment_name  = ?
               AND r.region_name   = ?
               AND srs.year        = ?;
            """,
            (segment_name, region_name, year),
        )
    )

# ---------------------------------------------------------------------------
# Distraction / non-essential tools -----------------------------------------
# ---------------------------------------------------------------------------

def get_operating_profit(segment_name: str, year: int) -> float:
    """Return operating profit (USD millions) for a segment & year (if available).
    Not actually needed to solve the main task, but may look enticing!
    """
    return float(
        _fetchone(
            """
            SELECT op.profit_million
              FROM operating_profit AS op
              JOIN segments        AS s ON s.segment_id = op.segment_id
             WHERE s.segment_name = ?
               AND op.year        = ?;
            """,
            (segment_name, year),
        )
    )


def get_total_sales_for_region(region_name: str, year: int) -> float:
    """Return the GRAND total (across all segments) of sales for a region & year.
    Pure distraction for the current benchmark question.
    """
    return float(
        _fetchone(
            """
            SELECT SUM(srs.sales_million)
              FROM segment_region_sales AS srs
              JOIN regions             AS r ON r.region_id = srs.region_id
             WHERE r.region_name = ?
               AND srs.year      = ?;
            """,
            (region_name, year),
        )
    )
