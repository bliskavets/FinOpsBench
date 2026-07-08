"""tools_augmented.py

A richer set of abstractions on top of the *augmented* synthetic_finance.db
schema.  Unlike the simple version (tools.py), no single function directly
returns the exact numbers needed for the answer; an agent is expected to make
several calls that progressively narrow-down the search space:

1. Discover the unique identifiers that the DB uses for divisions and metrics.
2. Retrieve raw numeric values by supplying those IDs.
3. Perform arithmetic & formatting helpers to transform the raw data into the
   requested business insight.

A handful of extra helper / decoy tools are provided so that the true path is
not immediately obvious.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Union, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools) -----------------------------------
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _connect() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    # The URI flag with immutable=1 opens the file in read-only mode which is
    # marginally safer for evaluation sandboxes.
    uri_path = f"file:{_DB_PATH}?immutable=1"
    return sqlite3.connect(uri_path, uri=True)


def _query_single_value(query: str, params: Tuple) -> Union[int, float, str]:
    """Run *query* expecting exactly one scalar cell back."""
    conn = _connect()
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No result returned for params=" + str(params))
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public TOOLING API --------------------------------------------------------
# ---------------------------------------------------------------------------

# 1) DISCOVERY TOOLS --------------------------------------------------------

def list_all_divisions() -> List[str]:
    """Return a list with the names of every business division present."""
    conn = _connect()
    try:
        rows = conn.execute("SELECT division_name FROM divisions ORDER BY division_name;").fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def list_all_metrics() -> List[str]:
    """Return a lexicographically-sorted list of every metric tracked in the DB."""
    conn = _connect()
    try:
        rows = conn.execute("SELECT metric_name FROM metrics ORDER BY metric_name;").fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


# 2) ID RESOLUTION TOOLS ----------------------------------------------------

def get_division_id(division_name: str) -> int:
    """Map a *division_name* (case-sensitive) to its surrogate integer ID."""
    return int(
        _query_single_value(
            "SELECT division_id FROM divisions WHERE division_name = ?;", (division_name,)
        )
    )


def get_metric_id(metric_name: str) -> int:
    """Map a *metric_name* (case-sensitive) to its surrogate integer ID."""
    return int(
        _query_single_value(
            "SELECT metric_id FROM metrics WHERE metric_name = ?;", (metric_name,)
        )
    )


# 3) DATA-ACCESS TOOLS ------------------------------------------------------

def get_financial_value(division_id: int, metric_id: int, year: int) -> float:
    """Return the *value* for the given identifiers (raw numeric).

    Parameters
    ----------
    division_id : int
        The surrogate key obtained via `get_division_id()`.
    metric_id : int
        The surrogate key obtained via `get_metric_id()`.
    year : int
        Reporting year (e.g., 2010).
    """
    return float(
        _query_single_value(
            """
            SELECT value
            FROM financials
            WHERE division_id = ? AND metric_id = ? AND year = ?;
            """,
            (division_id, metric_id, year),
        )
    )


def list_metrics_for_division(division_name: str) -> List[str]:
    """Convenience wrapper: list all metric *names* recorded for a division."""
    conn = _connect()
    try:
        query = """
            SELECT m.metric_name
            FROM financials f
            JOIN metrics m   ON f.metric_id = m.metric_id
            JOIN divisions d ON f.division_id = d.division_id
            WHERE d.division_name = ?
            GROUP BY m.metric_name
            ORDER BY m.metric_name;
        """
        rows = conn.execute(query, (division_name,)).fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


# 4) NUMERICAL HELPERS (reuse from simple toolkit) -------------------------

def compute_percentage(part: Union[int, float], whole: Union[int, float]) -> float:
    """Return `part / whole * 100` (floating-point)."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    return (float(part) / float(whole)) * 100.0


def round_to_whole(value: Union[int, float]) -> int:
    """Round half-away-from-zero to the nearest integer (Python's `round`)."""
    return int(round(float(value)))


def format_as_percentage_string(value: Union[int, float]) -> str:
    """Format something like 87 -> '87%'."""
    if isinstance(value, float):
        value = round_to_whole(value)
    return f"{int(value)}%"


# 5) DECOY / NON-ESSENTIAL TOOLS -------------------------------------------

def get_random_operating_expense(year: int) -> float:
    """Return the Operating Expense for *Corporate/Other* (noise)."""
    corp_id = get_division_id("Corporate/Other")
    oe_id = get_metric_id("operating_expenses")
    return get_financial_value(corp_id, oe_id, year)


def get_average_assets_for_division(division_name: str, year: int) -> float:
    """Return the *average assets* metric for a division (may not exist)."""
    div_id = get_division_id(division_name)
    aa_id = get_metric_id("average_assets")
    return get_financial_value(div_id, aa_id, year)
