import sqlite3
from pathlib import Path
from typing import Tuple, Optional

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level DB helper (kept private – not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_assumption(year: int, metric: str) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Return (min_value, max_value, single_value) for the given metric & year."""
    con = sqlite3.connect(str(DB_PATH))
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT min_value, max_value, single_value
            FROM assumptions
            WHERE year = ? AND metric = ?;
            """,
            (year, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for metric '{metric}' in year {year}.")
        return row  # type: ignore[return-value]
    finally:
        con.close()

# ---------------------------------------------------------------------------
# Public tools – these are meant to be used by the agent.
# ---------------------------------------------------------------------------

def get_risk_free_rate_range(year: int) -> Tuple[float, float]:
    """
    Retrieve the minimum and maximum risk-free rate (as percentages, e.g. 1.61) for the
    specified year.
    Returns (min_rate, max_rate).
    """
    min_val, max_val, single_val = _fetch_assumption(year, "risk_free_rate")
    if single_val is not None:
        # Only a single value stored – treat min == max == single
        return single_val, single_val
    if min_val is None or max_val is None:
        raise ValueError("Incomplete range data in database.")
    return float(min_val), float(max_val)


def compute_average_rate(min_rate: float, max_rate: float) -> float:
    """Return the arithmetic mean of two numeric rates (percent values)."""
    return (min_rate + max_rate) / 2


def format_percentage(rate: float, digits: int = 3) -> str:
    """Format a numeric rate into a percentage string with given decimal digits."""
    fmt = f"{{:.{digits}f}}%"
    formatted = fmt.format(rate)
    # strip trailing zeros and potentially the dot
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".") + "%"
    return formatted
