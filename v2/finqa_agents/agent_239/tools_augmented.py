import sqlite3
from typing import Tuple, List, Optional

DB_PATH = "synthetic_finance.db"  # single source of truth for the augmented DB

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetchone(query: str, params: Tuple) -> Optional[tuple]:
    """Run a SELECT that is expected to return at most one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetchall(query: str, params: Tuple = tuple()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools that an external reasoning agent can call
# ---------------------------------------------------------------------------


def lookup_metric_source(logical_metric: str) -> Tuple[str, str]:
    """Return the (table_name, key) pair that stores the requested logical metric.

    Parameters
    ----------
    logical_metric : str
        A human-readable name such as "cash from operations" or "non cash items".

    Returns
    -------
    (table_name, key) : tuple(str, str)
        table_name  – where the data lives ("cashflow_summary" or "reconciliation_items")
        key         – the value to look-up inside that table (e.g. category or item_name)

    Raises
    ------
    ValueError if the logical metric is unknown.
    """
    row = _fetchone(
        """SELECT target_table, target_key
            FROM metric_map
            WHERE lower(logical_metric) = lower(?) LIMIT 1;""",
        (logical_metric,),
    )
    if row is None:
        raise ValueError(f"Metric '{logical_metric}' not found in mapping table.")
    return row[0], row[1]


def get_cashflow_amount(year: int, category: str) -> float:
    """Return amount (in millions) for the specified cash-flow category and year."""
    row = _fetchone(
        """SELECT amount_millions FROM cashflow_summary
            WHERE year = ? AND lower(category) = lower(?) LIMIT 1;""",
        (year, category),
    )
    if row is None:
        raise ValueError(
            f"Cash-flow category '{category}' for year {year} not available in DB.")
    return float(row[0])


def get_reconciliation_amount(year: int, item_name: str) -> float:
    """Return amount (in millions) for the specified reconciliation item and year."""
    row = _fetchone(
        """SELECT amount_millions FROM reconciliation_items
            WHERE year = ? AND lower(item_name) = lower(?) LIMIT 1;""",
        (year, item_name),
    )
    if row is None:
        raise ValueError(
            f"Reconciliation item '{item_name}' for year {year} not found.")
    return float(row[0])


def calculate_percentage(numerator: float, denominator: float, decimals: int = 0) -> str:
    """Utility to format *numerator/denominator* as percentage string."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    pct = (numerator / denominator) * 100
    pct_rounded = round(pct, decimals)
    if decimals == 0:
        pct_rounded = int(pct_rounded)
    return f"{pct_rounded}%"

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not strictly necessary for target Q
# ---------------------------------------------------------------------------

def list_all_metric_names() -> List[str]:
    """Return every logical metric name known to the system (may include noise)."""
    rows = _fetchall("SELECT logical_metric FROM metric_map;")
    return [r[0] for r in rows]


def get_capital_expenditure(year: int) -> float:
    """Return capital expenditure for given year (in millions). Not needed for Q."""
    row = _fetchone(
        "SELECT amount_millions FROM capital_expenditures WHERE year = ? LIMIT 1;",
        (year,),
    )
    if row is None:
        raise ValueError(f"Capital expenditure for year {year} not present.")
    return float(row[0])