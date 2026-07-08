import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Optional

"""
This module exposes a richer set of abstractions ("tools") that an agent can
rely upon when interacting with the *augmented* version of the synthetic
finance database.  None of the tools allow direct SQL access – they all enforce
purpose-built, business-oriented queries so that the agent must chain several
calls to reach the final answer.

The schema (see `synthetic_db_generator_augmented.py`) contains:
    • segments(id, name)
    • line_items(id, segment_id, name)
    • revenues(id, line_item_id, year, amount_millions)

Only the *Investing & Lending* segment actually contains figures relevant to
our evaluation question; the remaining segments are distractors.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – obtain a read-only connection so that tools are safe to
# invoke concurrently (SQLite allows multiple readers).
# ---------------------------------------------------------------------------

def _conn() -> sqlite3.Connection:
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Exported TOOL FUNCTIONS  ---------------------------------------------------
# ---------------------------------------------------------------------------

def list_all_segments() -> List[str]:
    """Return the names of all business segments recorded in the database."""
    with _conn() as con:
        cur = con.cursor()
        cur.execute("SELECT name FROM segments ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def list_line_items(segment_name: str) -> List[str]:
    """Return every revenue line-item that belongs to the specified segment."""
    with _conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT li.name
            FROM line_items li
            JOIN segments s ON s.id = li.segment_id
            WHERE LOWER(s.name) = LOWER(?)
            ORDER BY li.name
            """,
            (segment_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_revenue_amount(segment_name: str, line_item_name: str, year: int) -> float:
    """
    Fetch the amount (in *millions* of USD) recognised for the given
    segment → line-item → year tuple.
    """
    with _conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT r.amount_millions
            FROM revenues r
            JOIN line_items li   ON li.id = r.line_item_id
            JOIN segments    s   ON s.id  = li.segment_id
            WHERE LOWER(s.name)      = LOWER(?)
              AND LOWER(li.name)     = LOWER(?)
              AND r.year             = ?
            """,
            (segment_name, line_item_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No revenue found for segment='{segment_name}', line_item='{line_item_name}', year={year}."
            )
        return float(row[0])


def get_all_revenues_for_year(year: int) -> Dict[Tuple[str, str], float]:
    """
    Convenience explorer: returns a mapping
        { (segment_name, line_item_name): amount }
    for *all* entries present in the given year.  This intentionally provides
    an overwhelming amount of data; an agent must still identify the correct
    (segment, line-item) pair.
    """
    with _conn() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT s.name, li.name, r.amount_millions
            FROM revenues r
            JOIN line_items li ON li.id = r.line_item_id
            JOIN segments s    ON s.id  = li.segment_id
            WHERE r.year = ?
            """,
            (year,),
        )
        return {(seg, item): float(amount) for seg, item, amount in cur.fetchall()}


def compute_percentage(part_value: float, total_value: float, decimal_places: int = 2) -> float:
    """
    Pure utility math helper – calculate *part / total × 100*.
    Provided as a tool to encourage chaining even for basic arithmetic.
    """
    if total_value == 0:
        raise ZeroDivisionError("total_value cannot be zero when computing a percentage")
    return round((part_value / total_value) * 100, decimal_places)


__all__ = [
    "list_all_segments",
    "list_line_items",
    "get_revenue_amount",
    "get_all_revenues_for_year",
    "compute_percentage",
]