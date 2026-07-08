import sqlite3
from typing import List, Optional

"""
Augmented toolset that communicates with the richer synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

The tools intentionally expose the information through several abstractions in
order to force multi-step reasoning.
"""

DB_PATH = "synthetic_finance.db"  # expected location of the DB (relative path)

###############################################################################
# Internal helper (NOT exposed as a tool)                                     #
###############################################################################

def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Utility to execute a read-only SQL query and return all fetched rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

###############################################################################
# Public tools                                                                #
###############################################################################

# ---------------------------------------------------------------------------
# Metric discovery                                                            
# ---------------------------------------------------------------------------

def list_canonical_metrics() -> List[str]:
    """
    Return all *canonical* metric names that appear in the `metrics` table.
    These names are unique identifiers (e.g. "cash_flows_on_retained_interests").
    """
    rows = _run_query("SELECT name FROM metrics ORDER BY name")
    return [r[0] for r in rows]


def list_aliases_for_metric(metric_name: str) -> List[str]:
    """
    Given a canonical metric name, return every textual alias that maps to that
    metric (0 or more).  Aliases are stored in the `metric_aliases` table and
    are meant to add an indirection layer.
    """
    rows = _run_query(
        """
        SELECT ma.alias
        FROM metric_aliases AS ma
        JOIN metrics         AS m ON m.metric_id = ma.metric_id
        WHERE m.name = ?
        ORDER BY ma.alias
        """,
        (metric_name,),
    )
    return [r[0] for r in rows]


def search_canonical_metrics_by_keyword(keyword: str) -> List[str]:
    """
    Return the canonical metric names that contain the provided *keyword*
    (case-insensitive substring match).  This is a coarse search tool that can
    be used to discover relevant metrics when the exact identifier is unknown.
    """
    keyword_low = keyword.lower()
    candidates = list_canonical_metrics()
    return [m for m in candidates if keyword_low in m.lower()]

# ---------------------------------------------------------------------------
# Year & amount retrieval                                                     
# ---------------------------------------------------------------------------

def list_years_for_metric(metric_name: str) -> List[int]:
    """
    List all fiscal years that have data for the given metric, sorted
    descending (newest first).
    """
    rows = _run_query(
        """
        SELECT year FROM yearly_metric_amounts AS y
        JOIN metrics AS m ON m.metric_id = y.metric_id
        WHERE m.name = ?
        ORDER BY year DESC
        """,
        (metric_name,),
    )
    return [r[0] for r in rows]


def get_metric_amount_for_year(metric_name: str, year: int) -> Optional[int]:
    """
    Fetch the amount (in millions) for a given (metric, year) pair.
    If the pair does not exist, None is returned.
    """
    rows = _run_query(
        """
        SELECT amount_mil FROM yearly_metric_amounts AS y
        JOIN metrics AS m ON m.metric_id = y.metric_id
        WHERE m.name = ? AND y.year = ?
        """,
        (metric_name, year),
    )
    return rows[0][0] if rows else None

# ---------------------------------------------------------------------------
# Distraction tools (not needed for the correct answer)                       
# ---------------------------------------------------------------------------

def list_asset_classes() -> List[str]:
    """Return all asset classes that appear in the `asset_classes` table."""
    rows = _run_query("SELECT asset_name FROM asset_classes ORDER BY asset_name")
    return [r[0] for r in rows]


def get_securitization_summary(asset_name: str, year: int) -> Optional[int]:
    """
    Return the securitization amount (in millions) for a given asset class and
    year from the `securitization_summary` table.  Purely a distraction: the
    information is *not* required for answering the main question.
    """
    rows = _run_query(
        """
        SELECT ss.amount_mil
        FROM securitization_summary AS ss
        JOIN asset_classes        AS ac ON ac.asset_id = ss.asset_id
        WHERE ac.asset_name = ? AND ss.year = ?
        """,
        (asset_name, year),
    )
    return rows[0][0] if rows else None