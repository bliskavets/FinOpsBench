import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def fetch_metric_value(metric_name: str, fiscal_year: int) -> Optional[float]:
    """
    Retrieve the numeric value (in millions of USD) for a given financial metric
    and fiscal year.

    Parameters
    ----------
    metric_name : str
        The name of the financial metric, e.g. "total operating expenses".
    fiscal_year : int
        The fiscal year (e.g. 2016, 2017, 2018).

    Returns
    -------
    float or None
        The metric value if it exists, otherwise None.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value_musd
              FROM financial_metrics
             WHERE metric_name = ?
               AND fiscal_year  = ?
            """,
            (metric_name.lower(), fiscal_year),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


def compute_percentage_change(old_value: float, new_value: float, round_to_int: bool = True) -> float:
    """
    Compute the percentage change from `old_value` to `new_value`.
    The formula used is: (new_value - old_value) / old_value * 100.

    Parameters
    ----------
    old_value : float
        The initial value (base of the comparison).
    new_value : float
        The final value whose change is being measured.
    round_to_int : bool, default True
        Whether to round the result to the nearest whole number.

    Returns
    -------
    float
        The percentage change. Negative values indicate a decrease.
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change")
    pct = (new_value - old_value) / old_value * 100
    return round(pct) if round_to_int else pct