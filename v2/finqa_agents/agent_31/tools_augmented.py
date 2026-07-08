"""tools_augmented.py
Extended tool-set built on top of the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

Design goals
------------
1.  Make the path to the answer multi-hop rather than a single SQL query.
2.  Expose only *abstract* helper functions – the agent never sees raw SQL nor
    table/column names.
3.  Add several distracting (yet perfectly valid) tools that are **not**
    required for the correct solution, increasing the search space for the
    agent.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers – *not* exported.
# ---------------------------------------------------------------------------


def _get_conn() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite DB, raising if it does not exist."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database '{_DB_PATH}' does not exist. Run the DB generator first."
        )
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------


def list_fiscal_years() -> List[int]:
    """Return *all* fiscal years that have any data in the database.

    Example
    -------
    >>> list_fiscal_years()
    [2013, 2014, 2015, 2016, 2017, 2018]
    """
    with _get_conn() as conn:
        cur = conn.execute("SELECT fiscal_year FROM year_ref ORDER BY fiscal_year;")
        rows = cur.fetchall()
    return [int(y) for (y,) in rows]


def list_metric_codes_for_year(year: int) -> List[str]:
    """Return a list of metric *codes* (e.g. ``"revenue_pct"``) recorded for the
    supplied fiscal *year*.

    The agent must use this to discover what metrics are available before it
    can pull actual numbers.
    """
    query = (
        "SELECT DISTINCT metric_code "
        "FROM quarterly_metrics qm "
        "JOIN year_ref y ON y.year_id = qm.year_id "
        "WHERE y.fiscal_year = ? "
        "ORDER BY metric_code;"
    )
    with _get_conn() as conn:
        cur = conn.execute(query, (year,))
        rows = cur.fetchall()
    return [code for (code,) in rows]


def list_quarters_for_year_and_metric(year: int, metric_code: str) -> List[str]:
    """Return quarter *names* that contain the given *metric_code* for *year*.

    Quarters are ordered chronologically: ["first", "second", "third", "fourth"].
    """
    query = (
        "SELECT qr.name "
        "FROM quarterly_metrics qm "
        "JOIN year_ref y  ON y.year_id  = qm.year_id "
        "JOIN quarter_ref qr ON qr.quarter_id = qm.quarter_id "
        "WHERE y.fiscal_year = ? AND qm.metric_code = ? "
        "ORDER BY qr.q_order;"
    )
    with _get_conn() as conn:
        cur = conn.execute(query, (year, metric_code))
        rows = cur.fetchall()
    return [q for (q,) in rows]


def get_metric_value(year: int, quarter: str, metric_code: str) -> float:
    """Return the *numeric* value for the requested *(year, quarter, metric_code)*.

    Raises ``ValueError`` if the triple does not exist.
    """
    query = (
        "SELECT qm.value_num "
        "FROM quarterly_metrics qm "
        "JOIN year_ref y  ON y.year_id  = qm.year_id "
        "JOIN quarter_ref qr ON qr.quarter_id = qm.quarter_id "
        "WHERE y.fiscal_year = ? AND qr.name = ? AND qm.metric_code = ?;"
    )
    with _get_conn() as conn:
        cur = conn.execute(query, (year, quarter, metric_code))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data found for year={year}, quarter='{quarter}', metric='{metric_code}'."
        )
    return float(row[0])


# --------------------------  Distractor / bonus tools  ----------------------


def get_remediation_costs_for_year(year: int) -> Dict[str, float]:
    """Return a mapping ``{site_id: cost_musd}`` of environmental remediation
    costs for the specified *year*.

    This tool is **irrelevant** for answering the current question, but it is a
    plausible data-exploration path that might distract an unaware agent.
    """
    query = (
        "SELECT r.site_id, r.cost_musd "
        "FROM remediation_costs r "
        "JOIN year_ref y ON y.year_id = r.year_id "
        "WHERE y.fiscal_year = ?;"
    )
    with _get_conn() as conn:
        cur = conn.execute(query, (year,))
        rows = cur.fetchall()
    return {int(site_id): float(cost) for site_id, cost in rows}


__all__ = [
    "list_fiscal_years",
    "list_metric_codes_for_year",
    "list_quarters_for_year_and_metric",
    "get_metric_value",
    "get_remediation_costs_for_year",  # decoy
]
