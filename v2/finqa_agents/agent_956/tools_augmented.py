"""tools_augmented.py – High-level helper functions that sit *on top* of the
augmented synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.

The agent is **not** allowed to execute raw SQL; instead, it must rely on the
abstractions below.  We purposefully expose multiple granular helpers so that a
solution requires several hops of reasoning / calls.
"""

import sqlite3
from typing import List, Optional, Tuple

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed to the agent)
###############################################################################

def _fetch_one(query: str, params: Tuple = ()) -> Optional[int]:
    """Run a query expected to return a single row/column and return that value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tools – *each* function is considered a single tool call for the agent
###############################################################################

# ---------------------------------------------------------------------------
# Discovery helpers – allow the agent to "learn" what segments & metrics exist
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return a list of all business segment names available in the database."""
    rows = _fetch_all("SELECT segment_name FROM segments ORDER BY segment_name")
    return [r[0] for r in rows]


def list_financial_metrics() -> List[str]:
    """Return all financial metric names (e.g. sales, operating_profit, assets)."""
    rows = _fetch_all("SELECT metric_name FROM financial_metrics ORDER BY metric_name")
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# ID lookup helpers – translate *names* → surrogate‐key IDs
# ---------------------------------------------------------------------------

def get_segment_id(segment_name: str) -> Optional[int]:
    """Return the internal ID for a given segment name (or None if absent)."""
    return _fetch_one(
        "SELECT id FROM segments WHERE segment_name = ?", (segment_name,)
    )


def get_metric_id(metric_name: str) -> Optional[int]:
    """Return the internal ID for a given financial metric (or None if absent)."""
    return _fetch_one(
        "SELECT id FROM financial_metrics WHERE metric_name = ?", (metric_name,)
    )

# ---------------------------------------------------------------------------
# Fact retrieval helpers
# ---------------------------------------------------------------------------

def get_segment_metric_value(segment_id: int, metric_id: int, year: int) -> Optional[int]:
    """Return the *value* (in USD millions) for a (segment, metric, year) triple.
    Parameters
    ----------
    segment_id : int
        Surrogate key obtained via `get_segment_id()`.
    metric_id : int
        Surrogate key obtained via `get_metric_id()`.
    year : int
        Calendar year (e.g., 2008).
    Returns
    -------
    int or None
        The requested value or None if the triple does not exist.
    """
    return _fetch_one(
        """
        SELECT value
          FROM segment_financials
         WHERE segment_id = ? AND metric_id = ? AND year = ?
        """,
        (segment_id, metric_id, year),
    )


def list_years_for_segment_metric(segment_id: int, metric_id: int) -> List[int]:
    """Return all years for which we have data for the given segment/metric."""
    rows = _fetch_all(
        """
        SELECT year
          FROM segment_financials
         WHERE segment_id = ? AND metric_id = ?
         ORDER BY year
        """,
        (segment_id, metric_id),
    )
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Convenience wrappers (single-hop shortcuts – still require correct params)
# ---------------------------------------------------------------------------

def get_industrial_packaging_sales(year: int) -> Optional[int]:
    """Return Industrial Packaging *sales* for the specified year (USD millions)."""
    seg_id = get_segment_id("Industrial Packaging")
    met_id = get_metric_id("sales")
    if seg_id is None or met_id is None:
        return None
    return get_segment_metric_value(seg_id, met_id, year)

# ---------------------------------------------------------------------------
# Distractor helpers – could lure a poorly-reasoning agent
# ---------------------------------------------------------------------------

def get_forest_products_assets(year: int) -> Optional[int]:
    """Return *asset* value for the Forest Products segment (not relevant)."""
    seg_id = get_segment_id("Forest Products")
    met_id = get_metric_id("assets")
    if seg_id is None or met_id is None:
        return None
    return get_segment_metric_value(seg_id, met_id, year)


def get_random_segment_operating_profit(year: int) -> Optional[int]:
    """Return the operating profit for a *random* segment in a given year.
    Serves as a noisy distraction.
    """
    import random

    segments = list_segments()
    if not segments:
        return None
    random_seg = random.choice(segments)
    seg_id = get_segment_id(random_seg)
    met_id = get_metric_id("operating_profit")
    if seg_id is None or met_id is None:
        return None
    return get_segment_metric_value(seg_id, met_id, year)
