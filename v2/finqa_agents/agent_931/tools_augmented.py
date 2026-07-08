import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

"""
Augmented tools that wrap the more sophisticated database produced by
synthetic_db_generator_augmented.py.  Each function is deliberately small
and single-purpose so that an agent has to chain several calls together to
solve the task.  None of the tools exposes raw SQL; instead they provide a
minimal, business-oriented abstraction layer.
"""

###############################################################################
# Configuration                                                                
###############################################################################

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Low-level helpers (not intended to be used directly by the LLM)              
###############################################################################

def _connect():
    return sqlite3.connect(DB_PATH)

###############################################################################
# Exposed tools                                                                
###############################################################################

def list_revenue_segments() -> List[str]:
    """Return the list of all segment names sorted alphabetically."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name ASC;")
    out = [row[0] for row in cur.fetchall()]
    conn.close()
    return out


def list_categories_for_segment(segment: str) -> List[str]:
    """Given a segment name, return the revenue-category names that belong to it.
    Raises ValueError if the segment does not exist.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rc.name
        FROM revenue_categories rc
        JOIN segments s USING(segment_id)
        WHERE s.name = ?
        ORDER BY rc.name ASC;
        """,
        (segment,),
    )
    rows = cur.fetchall()
    conn.close()
    if not rows:
        raise ValueError(f"Unknown segment '{segment}'.")
    return [r[0] for r in rows]


def list_years_with_data(segment: str, category: str) -> List[int]:
    """Return the years for which we have revenue data for *segment/category*."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT yr.year
        FROM yearly_revenues yr
        JOIN revenue_categories rc ON rc.category_id = yr.category_id
        JOIN segments s ON s.segment_id = rc.segment_id
        WHERE s.name = ? AND rc.name = ?
        ORDER BY yr.year ASC;
        """,
        (segment, category),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    if not years:
        raise ValueError(f"No data for segment '{segment}' and category '{category}'.")
    return years


def get_category_revenue(segment: str, category: str, year: int) -> float:
    """Return *value_millions* for the given (segment, category, year).
    Raises ValueError if such a triple does not exist.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT yr.value_millions
        FROM yearly_revenues yr
        JOIN revenue_categories rc ON rc.category_id = yr.category_id
        JOIN segments s ON s.segment_id = rc.segment_id
        WHERE s.name = ? AND rc.name = ? AND yr.year = ?;
        """,
        (segment, category, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No revenue recorded for segment '{segment}', category '{category}', year {year}."
        )
    return float(row[0])


def compute_mean(values: List[float]) -> float:
    """Arithmetic mean of a list (helper math tool)."""
    if not values:
        raise ValueError("Cannot compute mean of empty list.")
    return sum(values) / len(values)

###############################################################################
# Distraction / supplementary tools                                            
###############################################################################


def top_categories_by_revenue(year: int, top_n: int = 3) -> List[Tuple[str, str, float]]:
    """Return the *top_n* categories (segment, category, value) by revenue for the
    supplied year.  Provided mostly as a decoy / exploration helper.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.name, rc.name, yr.value_millions
        FROM yearly_revenues yr
        JOIN revenue_categories rc USING(category_id)
        JOIN segments s USING(segment_id)
        WHERE yr.year = ?
        ORDER BY yr.value_millions DESC
        LIMIT ?;
        """,
        (year, top_n),
    )
    result = cur.fetchall()
    conn.close()
    return [(row[0], row[1], row[2]) for row in result]


def aggregate_segment_revenue(year: int) -> Dict[str, float]:
    """Return a mapping segment -> total revenue (millions) for the given year.
    Another helper that is *not* needed for the target question.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.name, SUM(yr.value_millions)
        FROM yearly_revenues yr
        JOIN revenue_categories rc USING(category_id)
        JOIN segments s USING(segment_id)
        WHERE yr.year = ?
        GROUP BY s.segment_id;
        """,
        (year,),
    )
    rows = cur.fetchall()
    conn.close()
    return {seg: total for seg, total in rows}
