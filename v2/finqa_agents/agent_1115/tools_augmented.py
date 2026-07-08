"""tools_augmented.py –  Augmented toolbox for agentic reasoning
==============================================================
This toolbox exposes a *curated* set of high-level helper functions that wrap
read-only SQL queries against the augmented synthetic finance database that was
produced by `synthetic_db_generator_augmented.py`.

Only abstractions that make sense to a financial analyst are surfaced.  No raw
SQL access is provided.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH: str = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite DB (URI mode)."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are the callables the agent sees
# ---------------------------------------------------------------------------

# --- Segment discovery tools -------------------------------------------------

def list_available_segments() -> List[str]:
    """Return a list of segment names that have any goodwill information."""
    query = """
        SELECT DISTINCT s.name
        FROM segments AS s
        JOIN goodwill_balances AS g ON g.segment_id = s.id
        ORDER BY s.name;
    """
    with _get_conn() as conn:
        names = [row[0] for row in conn.execute(query)]
    return names


def get_segment_id(segment_name: str) -> int:
    """Translate a human-readable *segment_name* to its numeric internal id.
    Raises a ValueError if the name is unknown.
    """
    with _get_conn() as conn:
        cur = conn.execute("SELECT id FROM segments WHERE name = ?;", (segment_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Segment '{segment_name}' does not exist.")
    return int(row[0])


# --- Goodwill specific tools -------------------------------------------------

def list_goodwill_years_for_segment(segment_name: str) -> List[int]:
    """Return all fiscal years for which goodwill carrying values are stored
    for the requested *segment_name* (ascending order)."""
    seg_id = get_segment_id(segment_name)
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT year FROM goodwill_balances WHERE segment_id = ? ORDER BY year;",
            (seg_id,),
        ).fetchall()
    return [r[0] for r in rows]


def get_goodwill_balance(segment_name: str, year: int) -> int:
    """Return the goodwill carrying value (whole dollars) for *segment_name* & *year*.
    Example: get_goodwill_balance("Trading & Investing", 2013) -> 1791809
    """
    seg_id = get_segment_id(segment_name)
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT carrying_value FROM goodwill_balances WHERE segment_id = ? AND year = ?;",
            (seg_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No goodwill balance found for segment='{segment_name}' in year={year}."
        )
    return int(row[0])


# --- Basic math helper -------------------------------------------------------

def compute_percentage_change(start_value: Union[int, float], end_value: Union[int, float]) -> int:
    """Return rounded percentage change from *start_value* to *end_value*.
    The sign follows the mathematical convention (negative if value decreased).
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero.")
    return round((end_value - start_value) / start_value * 100)


# --- Distractor / supplemental tools ----------------------------------------

def get_impairment_loss(segment_name: str, year: int) -> Tuple[int, str]:
    """Return the impairment loss recorded for the given *segment_name* & *year*.
    Also returns a short human-readable description.  While sometimes useful in
    broader analyses, this information is **not required** to compute changes
    in carrying value.
    """
    seg_id = get_segment_id(segment_name)
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT loss_amount FROM impairment_losses WHERE segment_id = ? AND year = ?;",
            (seg_id, year),
        )
        row = cur.fetchone()
    if row is None:
        return 0, "No impairment loss recorded for the specified segment/year."
    amount = int(row[0])
    if amount == 0:
        desc = "No impairment loss recorded for the specified segment/year."
    else:
        desc = (
            f"A total of ${amount:,.0f} impairment loss was recognised "
            f"for {segment_name} in {year}."
        )
    return amount, desc


def fetch_intangible_asset_mix(year: int) -> Dict[str, int]:
    """Return a mapping of intangible *asset_type* to carrying_value for *year*.
    Included purely as a red herring.
    """
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT asset_type, carrying_value FROM intangible_assets WHERE year = ?;",
            (year,),
        ).fetchall()
    return {atype: val for atype, val in rows}  # type: ignore