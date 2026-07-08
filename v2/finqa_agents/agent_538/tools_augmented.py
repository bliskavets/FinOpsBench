import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # must match the path produced by synthetic_db_generator_augmented.py


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *read-only* SQLite connection to the synthetic database."""
    # immutable=1 guarantees no accidental writes via tool layer
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Generic lookup tools (intentionally low-level so the agent needs >1 hop)
# ---------------------------------------------------------------------------

def get_company_id(ticker: str) -> int:
    """
    Return the internal numeric id that corresponds to the given company `ticker`.
    Example: ticker "HUM"  ->  1 (id value may differ because of auto-increment).
    """
    ticker = ticker.upper()
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM companies WHERE ticker = ?", (ticker,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown ticker: {ticker}")
        return row[0]


def list_company_tickers() -> List[str]:
    """Return a list of all company tickers available in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT ticker FROM companies ORDER BY ticker")
        return [r[0] for r in cur.fetchall()]


def get_metric_id(metric_name: str) -> int:
    """Return the internal id for a metric, e.g. "TOTAL_RETURN", "PRICE"."""
    name_up = metric_name.upper()
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM metrics WHERE name = ?", (name_up,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown metric name: {metric_name}")
        return row[0]


def list_metrics() -> List[str]:
    """Return all metric names available (can contain distractors)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY name")
        return [r[0] for r in cur.fetchall()]


def get_report_date_id(date_str: str) -> int:
    """Get the internal id for a report date like "12/31/2012"."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM report_dates WHERE date = ?", (date_str,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown date: {date_str}")
        return row[0]


def list_report_dates() -> List[str]:
    """Return all dates present in the database (chronological order)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT date FROM report_dates ORDER BY date")
        return [r[0] for r in cur.fetchall()]


# ---------------------------------------------------------------------------
# Semi-high-level data access
# ---------------------------------------------------------------------------

def get_metric_value(company_id: int, metric_name: str, date_str: str) -> float:
    """
    Fetch the numeric *value* for the requested (company, metric, date).
    The caller must provide the already-resolved `company_id` as well as the
    human-readable `metric_name` and `date_str`.
    """
    metric_id = get_metric_id(metric_name)
    date_id = get_report_date_id(date_str)

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM performance
            WHERE company_id = ? AND metric_id = ? AND date_id = ?
            """,
            (company_id, metric_id, date_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value for company_id={company_id}, metric={metric_name}, date={date_str}"
            )
        return row[0]


# ---------------------------------------------------------------------------
# Numeric helper (kept identical to non-augmented version so agent can reuse)
# ---------------------------------------------------------------------------

def calculate_percentage_change(start_value: float, end_value: float) -> float:
    """
    Compute percentage change from `start_value` to `end_value`.
    Returns negative values for declines.
    Example: start=162, end=128 -> -20.9876...
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero")
    return ((end_value - start_value) / start_value) * 100.0


# ---------------------------------------------------------------------------
# Some *distractor* tools that are NOT needed for the correct solution
# ---------------------------------------------------------------------------

def compute_average_metric(company_ticker: str, metric_name: str) -> float:
    """Return the arithmetic mean of `metric_name` across all dates for `company_ticker`."""
    cid = get_company_id(company_ticker)
    metric_id = get_metric_id(metric_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(value) FROM performance
            WHERE company_id = ? AND metric_id = ?
            """,
            (cid, metric_id),
        )
        return cur.fetchone()[0]


def list_companies_with_metric(metric_name: str) -> List[str]:
    """Return tickers for companies that have at least one entry for `metric_name`."""
    m_id = get_metric_id(metric_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT c.ticker
            FROM companies c
            JOIN performance p ON p.company_id = c.id
            WHERE p.metric_id = ?
            ORDER BY c.ticker
            """,
            (m_id,),
        )
        return [row[0] for row in cur.fetchall()]


__all__ = [
    # Core useful tools
    "get_company_id",
    "get_metric_id",
    "get_report_date_id",
    "get_metric_value",
    "calculate_percentage_change",
    "list_company_tickers",
    "list_metrics",
    "list_report_dates",
    # Distractors
    "compute_average_metric",
    "list_companies_with_metric",
]
