import sqlite3
from functools import lru_cache
from typing import List, Tuple, Dict

"""
Tools module (augmented)
=======================
These tools provide *indirect* access to the information that lives in the
augmented synthetic database produced by `synthetic_db_generator_augmented.py`.

The idea is to force an agent to compose several tool calls in order to reach
an answer.  For example, the agent must typically:
    1. Discover the metric code that corresponds to the textual description
       “Weighted-average common shares outstanding – basic …”.  This is done
       via `list_metrics()`.
    2. Discover or remember the ticker symbol that represents the company in
       question (Lockheed Martin → "LMCO").  The helper `list_companies()` can
       be used for that.
    3. Once the `metric_code` (e.g., ``basic_shares``) and the ticker
       (``LMCO``) are known, the agent can fetch the numeric values for the
       relevant years using `get_metric_value()`.
    4. Finally, the agent computes the percentage change with
       `calculate_percentage_change()` and converts it to a nicely formatted
       string via `format_percentage()`.

To distract overly eager agents, we also expose a couple of unrelated helper
functions (`get_treasury_shares`), while *not* exposing any generic raw-SQL
capabilities.
"""

DB_PATH = "synthetic_finance.db"  # default path used by the DB generator


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached SQLite connection to avoid reopening files."""
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row  # enable name-based access
    return con


def _fetchone(query: str, params: Tuple = ()):
    con = _get_connection()
    cur = con.execute(query, params)
    row = cur.fetchone()
    return row


def _fetchall(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    con = _get_connection()
    cur = con.execute(query, params)
    rows = cur.fetchall()
    return rows


# ---------------------------------------------------------------------------
# Publicly exposed tools
# ---------------------------------------------------------------------------


def list_companies() -> List[Tuple[str, str]]:
    """
    Return a list of *all* companies known to the database.

    Returns
    -------
    List[Tuple[str, str]]
        A list of (ticker, name) tuples.
    """
    rows = _fetchall("SELECT ticker, name FROM companies ORDER BY ticker;")
    return [(row["ticker"], row["name"]) for row in rows]


def list_metrics() -> List[Tuple[str, str]]:
    """
    Return a list of all metrics available in the database.

    Each entry is a tuple of (metric_code, description).
    """
    rows = _fetchall("SELECT metric_code, description FROM metrics ORDER BY metric_code;")
    return [(row["metric_code"], row["description"]) for row in rows]


def get_metric_value(ticker: str, metric_code: str, year: int) -> float:
    """
    Fetch the *value* for a particular `(ticker, metric_code, year)` triplet.

    Parameters
    ----------
    ticker : str
        The stock-market ticker symbol of the company (e.g., "LMCO").
    metric_code : str
        The internal code of the metric, such as "basic_shares".
    year : int
        The fiscal year of interest (e.g., 2016).

    Returns
    -------
    float
        The numeric value for the requested metric.
    """
    # Resolve the foreign keys first (makes the function composable and keeps
    # SQL easy to read).
    row = _fetchone("SELECT company_id FROM companies WHERE ticker = ?;", (ticker,))
    if row is None:
        raise ValueError(f"Unknown ticker '{ticker}'.")
    company_id = row["company_id"]

    row = _fetchone("SELECT metric_id FROM metrics WHERE metric_code = ?;", (metric_code,))
    if row is None:
        raise ValueError(f"Unknown metric_code '{metric_code}'.")
    metric_id = row["metric_id"]

    row = _fetchone(
        """
        SELECT value
        FROM yearly_share_values
        WHERE company_id = ? AND metric_id = ? AND year = ?;
        """,
        (company_id, metric_id, year),
    )
    if row is None:
        raise ValueError(
            f"No data point found for ticker={ticker}, metric={metric_code}, year={year}."
        )
    return float(row["value"])


def get_treasury_shares(ticker: str, year: int) -> float:
    """
    (Distractor) Return the number of treasury shares held for the company in
    the given year.  This metric is *not* useful for the target question but
    is provided to add noise to the toolset.
    """
    return get_metric_value(ticker, "treasury_shares", year)


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with a given number of decimals."""
    rounded = round(value, decimals)
    return f"{rounded:.{decimals}f}%"