import sqlite3
from typing import List, Dict

"""
Augmented toolset for interacting with the synthetic finance database.
All functions hide SQL details and expose only business-level operations so that
an LLM agent must chain several tool calls to finally obtain the desired result.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – internal, **not** exposed to the agent, therefore no docstring.
# ---------------------------------------------------------------------------

def _execute_query(query: str, params: tuple = ()):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools – every function below is intended to be callable by an agent.
# ---------------------------------------------------------------------------

def fetch_quarterly_revenue(segment_name: str, year: int) -> Dict[int, float]:
    """Return a mapping {quarter: revenue_mln} for the given segment and year.

    Parameters
    ----------
    segment_name : str
        Business or group segment name (case insensitive).
    year : int
        Fiscal year of interest.

    Returns
    -------
    Dict[int, float]
        Keys are 1..4 corresponding to calendar quarters, values are the revenue
        amounts in USD millions.
    """
    rows = _execute_query(
        """
        SELECT qr.quarter, qr.revenue_mln
        FROM segment s
        JOIN quarterly_revenue qr ON qr.segment_id = s.segment_id
        WHERE lower(s.name) = lower(?) AND qr.year = ?
        ORDER BY qr.quarter ASC;
        """,
        (segment_name, year),
    )
    if not rows:
        raise ValueError("No quarterly revenue found for the supplied parameters.")
    return {int(q): float(v) for q, v in rows}


def aggregate_revenue(quarterly_data: Dict[int, float]) -> float:
    """Sum quarterly revenue entries into a single annual figure.

    Parameters
    ----------
    quarterly_data : Dict[int, float]
        Mapping produced by `fetch_quarterly_revenue`.

    Returns
    -------
    float
        Total revenue for the year (USD millions).
    """
    if not quarterly_data:
        raise ValueError("quarterly_data must not be empty.")
    # Ensure we only sum numeric values
    return round(sum(float(v) for v in quarterly_data.values()), 2)


def compute_percentage(part_value: float, whole_value: float, decimals: int = 1) -> str:
    """Compute what percentage `part_value` is of `whole_value`.

    The result is rounded to the specified number of decimal places and returned
    as a string with the "%" sign (e.g. "48.3%").
    """
    if whole_value == 0:
        raise ZeroDivisionError("whole_value cannot be zero when calculating percentage.")
    pct = round(part_value / whole_value * 100, decimals)
    fmt = "{:." + str(decimals) + "f}%"
    return fmt.format(pct)


def list_business_segments(year: int = None) -> List[str]:
    """List all *business* (non-group) segment names optionally filtered by year.

    Useful for exploration. Group segments (e.g., combined reporting lines) are
    excluded to avoid confusing them with their underlying components unless
    explicitly required by the analyst.
    """
    if year is None:
        rows = _execute_query("SELECT name FROM segment WHERE segment_type = 'business';")
    else:
        rows = _execute_query(
            """
            SELECT DISTINCT s.name
            FROM segment s
            JOIN quarterly_revenue qr ON qr.segment_id = s.segment_id
            WHERE s.segment_type = 'business' AND qr.year = ?;
            """,
            (year,),
        )
    return [r[0] for r in rows]


def fetch_fx_rate(currency: str, year: int) -> float:
    """Return the average FX rate of the supplied currency to USD for the year.

    This information is *not* required for the headline revenue percentage but
    is provided to mimic a realistic financial-analysis environment.
    """
    rows = _execute_query(
        "SELECT rate_to_usd FROM fx_rate WHERE upper(currency) = upper(?) AND year = ?;",
        (currency, year),
    )
    if not rows:
        raise ValueError("No FX data for given currency and year.")
    return float(rows[0][0])
