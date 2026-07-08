import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location; the evaluation harness will place the DB here

# ------------- Low-level helper (kept private) -------------

def _fetch_metric(year: int, metric: str, db_path: str = DB_PATH) -> Optional[float]:
    """Internal helper – fetches a single numeric metric for the given year.
    Returns None if the metric is absent.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM financial_metrics
        WHERE year = ? AND metric = ?
        LIMIT 1;
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# ------------- Public tools -------------

def get_net_interest_income_managed(year: int) -> float:
    """Retrieve the firm-wide Net Interest Income on a managed basis for the requested year (in millions)."""
    value = _fetch_metric(year, "net_interest_income_managed")
    if value is None:
        raise ValueError(f"Net interest income managed not found for {year}")
    return value

def get_cib_markets_net_interest_income(year: int) -> float:
    """Return the Net Interest Income attributable solely to CIB Markets businesses for the requested year (in millions)."""
    value = _fetch_metric(year, "cib_markets_net_interest_income")
    if value is None:
        raise ValueError(f"CIB markets net interest income not found for {year}")
    return value

def calculate_share_as_percent(part: float, whole: float, decimals: int = 1) -> str:
    """Given a part and a whole, calculate the share expressed as a percentage string with the requested number of decimals.

    Example: calculate_share_as_percent(50, 200) -> "25.0%"
    """
    if whole == 0:
        raise ZeroDivisionError("Whole value cannot be zero when computing percentage.")
    percent = round((part / whole) * 100, decimals)
    return f"{percent}%"