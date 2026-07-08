import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default path for the synthetic DB created in the previous step


def _fetch_amount(category: str, period: str, db_path: str = DB_PATH) -> Optional[float]:
    """Private helper used by the public tools to fetch a single amount (in millions)
    from the contractual_obligations table. Returns None if no row is found.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM contractual_obligations
        WHERE category = ? AND period = ?
        LIMIT 1;
        """,
        (category, period),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Public Tools (visible to the agent)
# ---------------------------------------------------------------------------

def get_long_term_debt_obligation_amount(period: str) -> float:
    """Return the long-term debt obligation amount (in millions of dollars)
    for the specified period.

    Parameters
    ----------
    period : str
        One of the following: "total", "2006", "2007", "2008", "2009", "2010", "thereafter".
    """
    amount = _fetch_amount("long-term debt obligations", period)
    if amount is None:
        raise ValueError(f"No data for period '{period}'.")
    return amount


def get_lease_obligation_amount(period: str) -> float:
    """(Distractor) Return the lease obligation amount (in millions) for a given period."""
    amount = _fetch_amount("lease obligations", period)
    if amount is None:
        raise ValueError(f"No data for period '{period}'.")
    return amount


def calculate_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Compute `part` as a percentage of `whole` and format it with the specified
    number of decimal places followed by a percent sign.

    Examples
    --------
    >>> calculate_percentage(25, 200)
    '12.5%'
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' cannot be zero when computing percentage.")
    pct = (part / whole) * 100
    fmt = f"{{pct:.{precision}f}}%".format(pct=pct)
    return fmt
