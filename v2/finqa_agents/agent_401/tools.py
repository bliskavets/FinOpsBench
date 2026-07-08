import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by the generator

############################################################
# Helper – internal (not exposed as a tool)                #
############################################################

def _run_query(query: str, params: Tuple = ()) -> List[tuple]:
    """Execute a read-only query against the SQLite DB and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

############################################################
# Exposed tools                                            #
############################################################

def list_business_units() -> List[str]:
    """
    Return a list of all distinct business units that exist in the synthetic database.
    Useful when you are not sure about the exact canonical spelling of a unit.
    """
    rows = _run_query("SELECT DISTINCT business_unit FROM financial_metrics ORDER BY business_unit;")
    return [r[0] for r in rows]


def search_business_unit(keyword: str) -> List[str]:
    """
    Search business units whose name contains the provided keyword (case-insensitive).
    Returns a list of matching business unit names.  Helpful for fuzzy matching.
    """
    pattern = f"%{keyword.lower()}%"
    rows = _run_query(
        "SELECT DISTINCT business_unit FROM financial_metrics WHERE LOWER(business_unit) LIKE ? ORDER BY business_unit;",
        (pattern,),
    )
    return [r[0] for r in rows]


def get_metric_value(business_unit: str, year: int, metric: str) -> float:
    """
    Retrieve the numeric value (in millions of USD) for a specific metric of a given
    business unit and year.

    Parameters
    ----------
    business_unit : str
        Exact name of the business unit (e.g. "Insurance North American").
    year : int
        Calendar year (e.g. 2008).
    metric : str
        Name of the metric. Typical values: "catastrophe_losses", "prior_period_development".
    """
    rows = _run_query(
        """
        SELECT value_million FROM financial_metrics
        WHERE business_unit = ? AND year = ? AND metric = ?;
        """,
        (business_unit, year, metric),
    )
    if not rows:
        raise ValueError(
            f"No metric '{metric}' found for business unit '{business_unit}' and year {year}."
        )
    # There should be only one row
    return float(rows[0][0])


def compute_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """
    Compute the ratio of two numeric values and round it to the requested number of
    decimal places (default is 2).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing ratio.")
    return round(numerator / denominator, decimals)
