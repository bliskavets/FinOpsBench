import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # The database is expected to be generated beforehand by synthetic_db_generator.py

#####################################################################
# Utility (internal)                                                #
#####################################################################

def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Helper that runs a read-only query against the SQLite DB and returns rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

#####################################################################
# Public tools                                                      #
#####################################################################

def list_available_metrics() -> List[str]:
    """
    Return a list with the names of all metrics stored in the securitization_stats
    table.  Example metric names: "cash_flows_on_retained_interests",
    "total_assets_securitized", etc.
    """
    rows = _run_query("SELECT DISTINCT metric FROM securitization_stats")
    return [r[0] for r in rows]


def list_years_for_metric(metric: str) -> List[int]:
    """
    Given a metric name, return all fiscal years for which that metric is available,
    sorted in descending order (newest first).
    """
    rows = _run_query(
        "SELECT year FROM securitization_stats WHERE metric = ? ORDER BY year DESC",
        (metric,),
    )
    return [r[0] for r in rows]


def get_metric_amount_for_year(metric: str, year: int) -> Optional[int]:
    """
    Retrieve the amount (in millions) associated with a particular metric and year.
    If no data exists for the (metric, year) combination, None is returned.
    """
    rows = _run_query(
        "SELECT amount_millions FROM securitization_stats WHERE metric = ? AND year = ?",
        (metric, year),
    )
    return rows[0][0] if rows else None

# ------------------------------------------------------------------
# A potentially distracting tool (not needed for the correct answer)
# ------------------------------------------------------------------

def get_total_assets_securitized(year: int) -> Optional[int]:
    """
    Return the total amount (in millions) of assets securitized in the given year.
    Although useful in other contexts, this tool is *not* necessary to answer the
    question about cash flows on retained interests.
    """
    return get_metric_amount_for_year("total_assets_securitized", year)