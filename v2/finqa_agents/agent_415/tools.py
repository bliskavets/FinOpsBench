import sqlite3
from typing import Tuple

DB_PATH = "synthetic_finance.db"  # default name used by the DB generator

# -----------------------------------------------------------------------------
# Internal helpers (not exposed as tools but used by them)
# -----------------------------------------------------------------------------

def _get_connection():
    """Return a fresh connection to the synthetic finance database."""
    return sqlite3.connect(DB_PATH)

# -----------------------------------------------------------------------------
# Tool definitions – every function below is a callable tool the agent can use.
# -----------------------------------------------------------------------------


def get_income_statement_metric(year: int, metric: str) -> Tuple[float, str]:
    """Return a specific income-statement metric for a given year.

    Parameters
    ----------
    year : int
        Reporting year (e.g. 2007).
    metric : str
        Name of the metric as stored in the database (e.g. "net_income", "net_revenue").

    Returns
    -------
    tuple (amount, unit)
        amount : float – numeric value stored in the DB
        unit   : str   – textual unit (e.g. "thousands")

    Example (pseudo-code):
        amount, unit = get_income_statement_metric(2007, "net_income")
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount, unit
            FROM income_statement
            WHERE year = ? AND metric = ?
            """,
            (year, metric),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric}' for {year} not found.")
    return row[0], row[1]


def get_earnings_per_share(year: int, eps_type: str = "basic") -> float:
    """Retrieve the earnings-per-share figure for a given year.

    Parameters
    ----------
    year : int
        Reporting year (e.g. 2007).
    eps_type : str, default "basic"
        Which EPS variant to fetch ("basic", "diluted", etc.).

    Returns
    -------
    float
        EPS value expressed in dollars per share.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT eps
            FROM earnings_per_share
            WHERE year = ? AND eps_type = ?
            """,
            (year, eps_type),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"EPS '{eps_type}' for {year} not found.")
    return row[0]


def thousands_to_absolute(amount: float, unit: str) -> float:
    """Convert an amount recorded in thousands to its absolute value.

    If the provided `unit` is "thousands", the amount is multiplied by 1,000.
    Otherwise the value is returned unchanged. This helper lets an agent
    reason about scale explicitly instead of assuming implicit knowledge.
    """
    if unit.strip().lower() == "thousands":
        return amount * 1_000
    return amount
