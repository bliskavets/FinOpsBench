import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Internal helper – we keep it private (not exposed as a tool) so that we can
# change the data-access layer later without affecting the public tool API.
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _fetch_single_value(year: int, metric: str) -> float:
    """Low-level helper that fetches a single numeric value from the
    statement_metrics table. **Not** exposed directly to the agent – the agent
    must go through the public-facing tools defined below.
    """
    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM statement_metrics
        WHERE year = ? AND metric = ?
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No entry found for year={year}, metric={metric}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Public tools – each function below is meant to be callable by an agentic
# model.  ALL docstrings follow the smol-agents convention: the first line is a
# human-readable name; the rest explains what the tool does and how to use it.
# ---------------------------------------------------------------------------


def get_published_free_cash_flow(year: int) -> float:
    """Retrieve published free-cash-flow figure (in millions).  
    Input: year (e.g. 2007).  Output: free cash flow reported by the company
    for that year as a float.  Numbers are stored exactly as presented in the
    scenario (e.g. 440.4 for 2007).
    """
    return _fetch_single_value(year, "free_cash_flow")


def get_capital_spending(year: int) -> float:
    """Retrieve reported capital-spending amount (in millions).  
    Input: year (e.g. 2007).  Output: the cash outflow for capital spending.
    The value is **negative** because it is a cash outflow (e.g. ‑308.5 for
    2007).
    """
    return _fetch_single_value(year, "capital_spending")


def round_to_nearest_million(value: Union[int, float]) -> int:
    """Round a numeric value to the nearest whole million.  
    Use standard Python rounding rules (0.5 rounds away from zero). Returns an
    *integer*.
    """
    return int(round(float(value)))


def absolute_value(value: Union[int, float]) -> float:
    """Return the absolute (non-negative) value of the supplied number."""
    return abs(float(value))


def add_numbers(a: Union[int, float], b: Union[int, float]) -> float:
    """Add two numbers and return the result.  
    Useful as a generic arithmetic helper so agents can build multi-step
    solutions without doing maths in their heads.
    """
    return float(a) + float(b)
