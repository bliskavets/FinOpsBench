import sqlite3
from typing import Dict, List

DB_PATH = "synthetic_finance.db"  # default path created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Helper (internal) – open connection ------------------------------------------------

def _get_connection():
    """Return a read-only connection to the synthetic finance database."""
    # The URI mode=ro makes the connection fail if the file is missing and
    # guarantees no accidental writes from the agent side.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tools exposed to the agent --------------------------------------------------


def get_series_to_ticker_map() -> Dict[str, str]:
    """Return a mapping from Discovery share-class series letters (A / B / C)
    to the internal ticker symbols used in the database.

    Example:
        {
            "A": "disca",
            "B": "discb",
            "C": "disck"
        }

    This allows an agent that reasons in terms of *series* to translate that
    into the database-level *ticker* that subsequent tools expect.
    """
    return {
        "A": "disca",
        "B": "discb",
        "C": "disck",
    }


def get_latest_report_date() -> str:
    """Return the latest (most recent) report_date that exists in the database.

    The agent can call this once and then use the returned value in
    get_cumulative_return_on_date(). Doing so decouples the agent from hard-
    coding the 2012-12-31 date that appears in the original filing.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT MAX(report_date) FROM cumulative_returns;")
        latest, = cur.fetchone()
        return latest  # e.g. "2012-12-31"


def get_cumulative_return_on_date(ticker: str, report_date: str) -> float:
    """Look up the cumulative total return for a given security *ticker* on a
    specific *report_date* (ISO formatted YYYY-MM-DD).

    Args:
        ticker: The database ticker, e.g. "disck" or "s&p 500".
        report_date: A string such as "2012-12-31".

    Returns:
        The cumulative return value as a float.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM cumulative_returns
            WHERE security = ? AND report_date = ?;
            """,
            (ticker, report_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cumulative return found for security '{ticker}' on date '{report_date}'."
            )
        value, = row
        return float(value)


def calculate_percent_outperformance(subject_value: float, baseline_value: float) -> float:
    """Compute how much *subject_value* outperformed *baseline_value* expressed
    as a percentage of the baseline.

    Formula:
        (subject - baseline) / baseline * 100

    Returns the raw floating-point percentage (not rounded).
    """
    if baseline_value == 0:
        raise ZeroDivisionError("Baseline value cannot be zero when computing percent out-performance.")
    return (subject_value - baseline_value) / baseline_value * 100.0


# ---------------------------------------------------------------------------
# Convenience – list publicly exposed names ---------------------------------

__all__: List[str] = [
    "get_series_to_ticker_map",
    "get_latest_report_date",
    "get_cumulative_return_on_date",
    "calculate_percent_outperformance",
]