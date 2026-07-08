import sqlite3
import os
from typing import Union

# Default location of the sqlite file that synthetic_db_generator.py creates.
# Can be overridden by setting the environment variable ``SYN_DB_PATH`` so that
# unit-tests (or an agent running in a different working directory) can point
# to the DB without modifying code.
DB_PATH = os.getenv("SYN_DB_PATH", "synthetic_finance.db")


def _fetch_metric(year: int, metric_name: str) -> Union[float, None]:
    """Internal helper that queries the synthetic_finance.db for a single value.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g., 2016).
    metric_name : str
        The canonical metric identifier stored in the DB (e.g.,
        "operating_income", "income_tax_expense").

    Returns
    -------
    float | None
        The numeric value (in millions) for the requested metric/year, or
        ``None`` if the pair does not exist in the database.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM financial_metrics
        WHERE year = ? AND metric = ?
        LIMIT 1
        """,
        (year, metric_name),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])


# ---------------------------------------------------------------------------
# Public agent-facing tools
# ---------------------------------------------------------------------------

def get_operating_income(year: int) -> float:
    """Return the company’s operating income for a specified year (in millions).

    Example:
        >>> get_operating_income(2016)
        4570.0
    """
    result = _fetch_metric(year, "operating_income")
    if result is None:
        raise ValueError(f"Operating income for {year} not found in database")
    return result


def get_income_tax_expense(year: int) -> float:
    """Return the income tax expense for a specified year (in millions).

    Example:
        >>> get_income_tax_expense(2016)
        1290.0
    """
    result = _fetch_metric(year, "income_tax_expense")
    if result is None:
        raise ValueError(f"Income tax expense for {year} not found in database")
    return result


__all__ = [
    "get_operating_income",
    "get_income_tax_expense",
]