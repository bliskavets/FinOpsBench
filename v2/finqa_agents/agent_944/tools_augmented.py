import sqlite3
from typing import List, Optional

"""
This module exposes a richer set of helper-tools that sit on top of the
augmented finance database created by `synthetic_db_generator_augmented.py`.

All functions are intentionally “small” – they each answer only one very
specific question so that an LLM agent is required to compose several tool
calls to obtain the final solution.
"""

_DB_PATH = "synthetic_finance.db"  # default DB file name expected by graders


# ---------------------------------------------------------------------------
#                           INTERNAL DB HELPERS
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the finance database."""
    path = db_path or _DB_PATH
    # `check_same_thread=False` lets the connection be shared between calls if
    # the execution environment wants to, but is not strictly necessary here.
    return sqlite3.connect(path, check_same_thread=False)


# ---------------------------------------------------------------------------
#                          PUBLIC TOOLS FOR AGENTS
# ---------------------------------------------------------------------------
# Every function below is a potential tool that an autonomous agent can call.
# Docstrings are intentionally explicit so the model can understand how / why
# it should use a given helper.
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return the list of *codes* of all business segments present.

    Example result: ["RMS", "MFC", "AERO"]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM segments ORDER BY code ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_segment_id(segment_code: str) -> int:
    """Translate a human-readable segment *code* to its internal numeric id.

    Args:
        segment_code: For instance "RMS" / "MFC" / "AERO".

    Returns:
        The integer primary-key id used inside the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM segments WHERE code = ?;", (segment_code,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown segment code: {segment_code}")
    return row[0]


def list_financial_metrics() -> List[str]:
    """Return the list of *names* of all financial metrics stored in the DB.

    Example result: ["backlog", "net_sales", "operating_profit"] (order not
    guaranteed).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM financial_metrics ORDER BY name ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_metric_id(metric_name: str) -> int:
    """Translate metric *name* such as "net_sales" to its internal id."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM financial_metrics WHERE name = ?;", (metric_name,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown metric name: {metric_name}")
    return row[0]


def list_years_for_segment_metric(segment_code: str, metric_name: str) -> List[int]:
    """Return every year for which *that* segment has data for the given metric.

    This helper allows an agent to first discover which years are available
    before fetching individual values.
    """
    seg_id = get_segment_id(segment_code)
    met_id = get_metric_id(metric_name)

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT year
            FROM segment_financial_values
            WHERE segment_id = ? AND metric_id = ?
            ORDER BY year ASC;
            """,
            (seg_id, met_id),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_financial_value(segment_code: str, metric_name: str, year: int) -> int:
    """Retrieve a *single* numeric value (in millions) for the requested triple.

    Args:
        segment_code: Human label such as "RMS".
        metric_name:  Financial metric such as "net_sales".
        year:         Calendar year, e.g. 2015.

    Returns:
        Integer value stored in the DB (already expressed in millions USD).
    """
    seg_id = get_segment_id(segment_code)
    met_id = get_metric_id(metric_name)

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value_millions
            FROM segment_financial_values
            WHERE segment_id = ? AND metric_id = ? AND year = ?;
            """,
            (seg_id, met_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value found for segment={segment_code}, metric={metric_name}, year={year}"
        )
    return row[0]


# ---------------------------------------------------------------------------
#                           DISTRACTION / NOISE TOOLS
# ---------------------------------------------------------------------------
# These additional helpers expose alternative paths that are *not* required to
# answer the target question but may look tempting for an unguided model.
# ---------------------------------------------------------------------------

def get_companywide_metric(year: int, metric_name: str) -> int:
    """Return the company-wide number obtained by summing all segments.

    This tool is a red-herring for the current benchmark question but could
    legitimately be useful for other analyses.
    """
    met_id = get_metric_id(metric_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(value_millions)
            FROM segment_financial_values
            WHERE metric_id = ? AND year = ?;
            """,
            (met_id, year),
        )
        row = cur.fetchone()
    return row[0] if row and row[0] is not None else 0


def get_operating_profit(segment_code: str, year: int) -> int:
    """Convenience wrapper to directly obtain operating profit (metric #2)."""
    return get_financial_value(segment_code, "operating_profit", year)


def get_backlog(segment_code: str, year: int) -> int:
    """Convenience wrapper to directly obtain backlog (metric #3)."""
    return get_financial_value(segment_code, "backlog", year)
