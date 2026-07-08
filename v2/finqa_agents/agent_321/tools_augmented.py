import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

"""
Tools (augmented set)
=====================
High-level, human-friendly helpers that give an LLM **indirect** access to the
augmented synthetic_finance.db produced by *synthetic_db_generator_augmented.py*.

Design goals of the tool-API:
• No raw SQL is exposed to the agent.
• The answer to the target question requires **multiple** sequential tool calls.
  For instance, to obtain the most recent operating-profit *increase* for a
  business unit, the agent must:
    1. Discover available years that contain such an event.
    2. Pick the latest year from that list.
    3. Fetch the amount for that (unit, metric, direction, year) key.
• Several extra / distracting tools are provided to enlarge the action space.
"""

# ---------------------------------------------------------------------------
# Location of the SQLite DB --------------------------------------------------
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (not exposed) ----------------------------------------------
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
    """Run *sql* against the shared DB and return all rows (Row factory)."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Did you run the generator?"
        )
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_business_units() -> List[str]:
    """Return every business unit name present in the finance DB."""
    rows = _run_query("SELECT name FROM business_units ORDER BY name ASC;")
    return [r["name"] for r in rows]


def list_available_metrics(unit_name: Optional[str] = None) -> List[str]:
    """List distinct *metric* values (e.g. operating_profit, net_sales).

    If *unit_name* is provided, restrict the search to that business unit;
    otherwise, return metrics seen in ANY unit.
    """
    if unit_name is None:
        rows = _run_query("SELECT DISTINCT metric FROM financial_events ORDER BY metric;")
    else:
        rows = _run_query(
            """
            SELECT DISTINCT fe.metric
            FROM financial_events fe
            JOIN business_units bu ON bu.id = fe.business_unit_id
            WHERE bu.name = ?
            ORDER BY fe.metric;
            """,
            (unit_name,),
        )
    return [r["metric"] for r in rows]


def get_years_for_metric(unit_name: str, *, metric: str, direction: str) -> List[int]:
    """Return a sorted list of *years* where *unit_name* recorded a financial
    event matching (*metric*, *direction*).  *direction* must be 'increase' or
    'decrease'.  The list is ascending (oldest→newest)."""
    rows = _run_query(
        """
        SELECT year
        FROM financial_events fe
        JOIN business_units bu ON bu.id = fe.business_unit_id
        WHERE bu.name = ? AND fe.metric = ? AND fe.change_direction = ?
        ORDER BY year ASC;
        """,
        (unit_name, metric, direction),
    )
    return [r["year"] for r in rows]


def get_amount_for_event(unit_name: str, *, metric: str, direction: str, year: int) -> Optional[float]:
    """Return the *amount_million* (always positive) for the unique financial
    event that matches (*unit_name*, *metric*, *direction*, *year*).
    If no such event exists, *None* is returned.
    """
    rows = _run_query(
        """
        SELECT amount_million
        FROM financial_events fe
        JOIN business_units bu ON bu.id = fe.business_unit_id
        WHERE bu.name = ? AND fe.metric = ? AND fe.change_direction = ? AND fe.year = ?
        LIMIT 1;
        """,
        (unit_name, metric, direction, year),
    )
    if not rows:
        return None
    return rows[0]["amount_million"]

# ------------- Supplementary / Distractor tools -----------------------------

def list_meta_keys() -> List[str]:
    """Return distinct *meta_key* values stored in *event_meta* table.
    (This information is **irrelevant** for the target question; it is included
    solely to enlarge the tool surface.)"""
    rows = _run_query("SELECT DISTINCT meta_key FROM event_meta ORDER BY meta_key;")
    return [r["meta_key"] for r in rows]


def fetch_meta_for_event(year: int, unit_name: str) -> List[Tuple[str, str]]:
    """Return (meta_key, meta_val) pairs for all meta attached to events
    belonging to *unit_name* during *year*.  Primarily a distractor tool."""
    rows = _run_query(
        """
        SELECT em.meta_key, em.meta_val
        FROM event_meta em
        JOIN financial_events fe ON fe.id = em.event_id
        JOIN business_units bu ON bu.id = fe.business_unit_id
        WHERE bu.name = ? AND fe.year = ?;
        """,
        (unit_name, year),
    )
    return [(r["meta_key"], r["meta_val"]) for r in rows]
