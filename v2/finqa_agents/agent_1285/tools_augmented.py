import sqlite3
from typing import Dict, List, Tuple, Any

DB_PATH = "synthetic_finance.db"  # default path produced by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helper -----------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the augmented synthetic DB."""
    # URI / mode=ro prevents accidental writes and will raise if the DB is missing
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tools (exposed to the agent) ---------------------------------------

# 1.  ────────────────────────────────────────────────────────────────────────

def get_discovery_series_info() -> List[Dict[str, str]]:
    """Return basic information for all Discovery share-class series that exist
    in the database.

    Output example (order not guaranteed):
        [
            {"letter": "A", "ticker": "disca"},
            {"letter": "B", "ticker": "discb"},
            {"letter": "C", "ticker": "disck"},
        ]

    The *letter* is extracted from the full_name column (e.g. "Discovery Series C").
    The agent can use the returned *ticker* in subsequent calls.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT full_name, ticker
            FROM security
            WHERE category = 'discovery';
            """
        )
        series: List[Dict[str, str]] = []
        for full_name, ticker in cur.fetchall():
            # We assume the naming pattern "Discovery Series X"
            parts = full_name.split()
            letter = parts[-1] if parts else ""  # should be "A", "B", "C", …
            series.append({"letter": letter, "ticker": ticker})
        return series

# 2.  ────────────────────────────────────────────────────────────────────────

def get_security_id(ticker: str) -> int:
    """Translate *ticker* (e.g. "disck") into the internal integer security_id.

    Raises: ValueError if the ticker is unknown.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM security WHERE ticker = ?;",
            (ticker,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Ticker '{ticker}' not found in the database.")
        (sid,) = row
        return int(sid)

# 3.  ────────────────────────────────────────────────────────────────────────

def get_latest_observation_date(metric: str = "cumulative_total_return") -> str:
    """Return the latest `as_of` date (ISO yyyy-mm-dd) available for *metric* in
    return_observation table.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT MAX(as_of) FROM return_observation WHERE metric = ?;",
            (metric,),
        )
        (latest,) = cur.fetchone()
        return latest

# 4.  ────────────────────────────────────────────────────────────────────────

def get_cumulative_total_return(security_id: int, as_of: str) -> float:
    """Fetch the cumulative total return for *security_id* as of *as_of* date."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM return_observation
            WHERE security_id = ? AND metric = 'cumulative_total_return' AND as_of = ?;
            """,
            (security_id, as_of),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cumulative total return for security_id={security_id} on {as_of}."
            )
        (val,) = row
        return float(val)

# 5.  ────────────────────────────────────────────────────────────────────────

def calculate_percent_outperformance(subject_value: float, baseline_value: float) -> float:
    """Return the percentage by which *subject_value* exceeds *baseline_value*.

    Formula: (subject - baseline) / baseline * 100.0
    """
    if baseline_value == 0:
        raise ZeroDivisionError("Baseline value cannot be zero.")
    return (subject_value - baseline_value) / baseline_value * 100.0

# 6.  ────────────────────────────────────────────────────────────────────────
# Extraneous / potentially distracting tools --------------------------------

def get_daily_closing_price(security_id: int, date: str) -> float:
    """Return the *daily_closing_price* metric for the given security & date.
    Mostly irrelevant for the question but available to the agent.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM return_observation
            WHERE security_id = ? AND metric = 'daily_closing_price' AND as_of = ?;
            """,
            (security_id, date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No daily closing price found for specified inputs.")
        (price,) = row
        return float(price)


def list_corporate_actions(security_id: int) -> List[Tuple[str, str]]:
    """Return a list of (action_date, action_type) tuples for the security.
    Not needed for solving the task but included as noise.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT action_date, action_type FROM corporate_action WHERE security_id = ?;",
            (security_id,),
        )
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Explicit export control ----------------------------------------------------

__all__: List[str] = [
    # Core tools required for the correct plan
    "get_discovery_series_info",
    "get_security_id",
    "get_latest_observation_date",
    "get_cumulative_total_return",
    "calculate_percent_outperformance",
    # Extra / distracting
    "get_daily_closing_price",
    "list_corporate_actions",
]