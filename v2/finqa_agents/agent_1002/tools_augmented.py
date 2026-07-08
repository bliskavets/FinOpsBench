import sqlite3
from typing import List, Optional, Tuple

"""
Extended set of tools that work with the augmented synthetic_finance.db produced
by synthetic_db_generator_augmented.py.

The augmented schema distributes information across several tables, therefore
these tools are intentionally granular.  An agent will usually need to compose
multiple tool calls (e.g. get an acquisition_id from a date and then fetch two
financial metrics) in order to arrive at the final answer.

The main tables of interest are:
    segments(id, name)
    acquisitions(id, segment_id, target, acquisition_date)
    acquisition_financials(id, acquisition_id, metric, value_million)
    distracting_metrics(id, acquisition_id, metric, value)

Only read-only SELECT queries are executed; direct access to the DB is not
exposed to the agent.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed as tools)                                      #
###############################################################################

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a SELECT query and return the first row (or None)."""
    rows = _fetchall(query, params)
    return None if not rows else rows[0]

###############################################################################
# Public tools                                                                 #
###############################################################################

# --------------------------------------------------------------------------- #
# Core navigation helpers                                                      #
# --------------------------------------------------------------------------- #

def list_acquisition_dates() -> List[str]:
    """Return all acquisition dates (ISO-8601 strings) available in the DB."""
    rows = _fetchall(
        "SELECT acquisition_date FROM acquisitions ORDER BY acquisition_date"
    )
    return [r[0] for r in rows]


def get_acquisition_id(acquisition_date: str) -> Optional[int]:
    """Given an acquisition date, return the unique acquisition_id.

    Returns None if no acquisition exists on the supplied date.
    """
    row = _fetchone(
        "SELECT id FROM acquisitions WHERE acquisition_date = ?",
        (acquisition_date,),
    )
    return None if row is None else row[0]


# --------------------------------------------------------------------------- #
# Financial metrics                                                            #
# --------------------------------------------------------------------------- #

def list_financial_metrics(acquisition_id: int) -> List[str]:
    """List all metric names recorded for a given acquisition_id in
    acquisition_financials.
    """
    rows = _fetchall(
        "SELECT DISTINCT metric FROM acquisition_financials WHERE acquisition_id = ?",
        (acquisition_id,),
    )
    return [r[0] for r in rows]


def get_financial_metric(acquisition_id: int, metric: str) -> Optional[float]:
    """Return the value (in millions of USD) for a specified metric name.

    Example metrics include "purchase_price" and "net_tangible_assets".
    Returns None if metric is not found for the given acquisition.
    """
    row = _fetchone(
        """
        SELECT value_million
        FROM acquisition_financials
        WHERE acquisition_id = ? AND metric = ?
        """,
        (acquisition_id, metric),
    )
    return None if row is None else float(row[0])

# --------------------------------------------------------------------------- #
# Segment / navigation utilities (mostly distractors but could be useful)      #
# --------------------------------------------------------------------------- #

def list_segment_names() -> List[str]:
    """Return all distinct segment names (Commercial, Government, etc.)."""
    rows = _fetchall("SELECT name FROM segments ORDER BY name")
    return [r[0] for r in rows]


def get_acquisition_ids_by_segment(segment_name: str) -> List[int]:
    """Return all acquisition ids associated with a given business segment."""
    rows = _fetchall(
        """
        SELECT a.id
        FROM acquisitions AS a
        JOIN segments AS s ON s.id = a.segment_id
        WHERE s.name = ?
        ORDER BY a.acquisition_date
        """,
        (segment_name,),
    )
    return [r[0] for r in rows]

# --------------------------------------------------------------------------- #
# Distractor information (not needed for the core answer)                      #
# --------------------------------------------------------------------------- #

def get_distracting_metric(acquisition_id: int, metric: str) -> Optional[float]:
    """Return a non-essential metric value for an acquisition.

    This exists purely to add noise; these metrics do not help answer the core
    question but may look tempting (e.g., goodwill, intangibles).
    """
    row = _fetchone(
        "SELECT value FROM distracting_metrics WHERE acquisition_id = ? AND metric = ?",
        (acquisition_id, metric),
    )
    return None if row is None else float(row[0])
