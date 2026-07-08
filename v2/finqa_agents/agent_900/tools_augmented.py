import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

"""
Augmented tool-set that works with the **augmented** synthetic_finance.db produced
by `synthetic_db_generator_augmented.py`.

The augmented database splits the RSU disclosure information between two tables:
    rsu_records  – identifying attributes (row_label, as_of_date)
    rsu_metrics  – metric_name / metric_value pairs linked by rsu_record_id

No tool exposes raw SQL; the agent must navigate through small, purpose-built
functions.  A correct solution path requires several hops:
    1) resolve (row_label, as_of_date) → rsu_record_id
    2) fetch the two metric values for that record
    3) multiply them to obtain the total dollar value (in thousands)

A handful of additional, completely irrelevant tools are also exposed to act as
decoys and make the reasoning space larger.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed)
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")


def _connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Return a **read-only** SQLite connection with Row factory."""
    uri = f"file:{db_path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _fetch_one(query: str, params: Tuple, column: str):
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[column]


def _fetch_all(query: str, params: Tuple) -> List[sqlite3.Row]:
    with _connect() as conn:
        return list(conn.execute(query, params))

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

# --- Stage 1 : identify RSU record ----------------------------------------

def find_rsu_record_id(row_label: str, as_of_date: Optional[str]) -> Optional[int]:
    """
    Resolve the *primary key* (`id`) of an RSU disclosure record.

    Parameters
    ----------
    row_label : str
        The textual label of the row (e.g. "nonvested", "granted", …).
    as_of_date : str | None
        ISO-8601 date that qualifies the record (may be NULL for non point-in-time).

    Returns
    -------
    Optional[int]
        The internal identifier, or `None` if no matching record exists.
    """
    query = """
        SELECT id FROM rsu_records
        WHERE row_label = ? AND as_of_date IS ?
    """
    # sqlite interprets "IS ?" so that "None" maps to actual NULL comparison.
    return _fetch_one(query, (row_label, as_of_date), "id")

# --- Stage 2 : retrieve individual metrics --------------------------------

def get_metric_value(record_id: int, metric_name: str) -> Optional[float]:
    """Return the numeric value of *metric_name* for a given RSU record id."""
    query = """
        SELECT metric_value FROM rsu_metrics
        WHERE rsu_record_id = ? AND metric_name = ?
    """
    return _fetch_one(query, (record_id, metric_name), "metric_value")


def list_metric_names(record_id: int) -> List[str]:
    """List the available metric names for a specific RSU record (utility)."""
    rows = _fetch_all(
        "SELECT metric_name FROM rsu_metrics WHERE rsu_record_id = ?;", (record_id,)
    )
    return [row["metric_name"] for row in rows]

# Convenience wrappers that make the two key metrics explicit --------------

def get_units_thousands_by_record(record_id: int) -> Optional[float]:
    """Shortcut to obtain the *units_thousands* metric for a record."""
    return get_metric_value(record_id, "units_thousands")


def get_fair_value_by_record(record_id: int) -> Optional[float]:
    """Shortcut to obtain the *fair_value* metric for a record."""
    return get_metric_value(record_id, "fair_value")

# --- Stage 3 : perform arithmetic -----------------------------------------

def multiply(a: float, b: float) -> float:
    """Return the product of two numbers.  (Simple on purpose; needed by agent.)"""
    return a * b

# ---------------------------------------------------------------------------
# Decoy / distraction tools -------------------------------------------------
# ---------------------------------------------------------------------------

def get_peer_total_return(peer_symbol: str, report_date: str) -> Optional[float]:
    """
    Retrieve the total shareholder return for a peer company on a given date.
    This information is irrelevant for answering the main question but may
    appear useful to a less disciplined agent.
    """
    query = """
        SELECT total_return FROM peer_group_returns
        WHERE peer_symbol = ? AND report_date = ?
    """
    return _fetch_one(query, (peer_symbol, report_date), "total_return")


def average_peer_return(report_date: str) -> Optional[float]:
    """Compute the average return of the whole peer group for *report_date*."""
    query = """
        SELECT AVG(total_return) AS avg_rtn FROM peer_group_returns
        WHERE report_date = ?
    """
    return _fetch_one(query, (report_date,), "avg_rtn")

# ---------------------------------------------------------------------------
# Export list (used by smol-agents ToolGathering utilities)
# ---------------------------------------------------------------------------

__all__ = [
    # Primary path tools
    "find_rsu_record_id",
    "get_metric_value",
    "list_metric_names",
    "get_units_thousands_by_record",
    "get_fair_value_by_record",
    "multiply",
    # Decoy tools
    "get_peer_total_return",
    "average_peer_return",
]