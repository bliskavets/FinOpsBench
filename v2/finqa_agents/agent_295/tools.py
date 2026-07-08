import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"

# ---------------------------
# Low-level DB accessor (private)
# ---------------------------

def _get_metric_amount(year: int, metric: str) -> float:
    """Internal helper that fetches *amount* for a given (year, metric) pair.
    The function keeps a very small LRU-cache so that repeated calls with the
    same arguments are cheap for agents that might call tools redundantly."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM cash_flow WHERE year = ? AND metric = ?;",
            (year, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for year={year}, metric={metric}")
        return float(row[0])
    finally:
        conn.close()

# Caching wrapper so repeated identical look-ups are fast.
_get_metric_amount_cached = lru_cache(maxsize=32)(_get_metric_amount)

# ------------------------------------------------------------------
# Public tools available to the agent (these are the ONLY exported symbols)
# ------------------------------------------------------------------


def get_cash_provided_by_operating_activities(year: int) -> float:
    """Return *Cash Provided by Operating Activities* (in millions of USD)
    for the specified fiscal *year*.
    Example: get_cash_provided_by_operating_activities(2013) -> 1548.2"""
    return _get_metric_amount_cached(year, "cash_provided_by_operating_activities")


def get_free_cash_flow(year: int) -> float:
    """Return *Free Cash Flow* (in millions of USD) for the specified fiscal *year*.
    Example: get_free_cash_flow(2013) -> 691.3"""
    return _get_metric_amount_cached(year, "free_cash_flow")


def compute_absolute_decline(cash_from_ops: float, free_cash_flow: float) -> float:
    """Compute the absolute decline (in millions) between *cash_from_ops* and
    *free_cash_flow*.

    absolute_decline = cash_from_ops - free_cash_flow"""
    return cash_from_ops - free_cash_flow


def compute_percentage(numerator: float, denominator: float, precision: int = 1) -> str:
    """Compute *numerator / denominator* expressed as a percentage. The result is
    returned as a formatted string rounded to *precision* decimal places and
    suffixed with a '%'.

    Example: compute_percentage(856, 1548.2, precision=1) -> '55.3%'."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero for percentage calculation")
    pct = numerator / denominator * 100
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)
