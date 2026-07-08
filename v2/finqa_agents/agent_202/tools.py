import sqlite3
from pathlib import Path
from typing import Union

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Low-level helpers (not exposed to the agent directly)                       #
###############################################################################

def _query_single_value(query: str, params: tuple = ()) -> Union[int, float]:
    """Execute a query that is expected to return a single scalar value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("Query returned no results: " + query)
        return row[0]

###############################################################################
# Tools available to the agent                                                #
###############################################################################

def get_share_based_compensation(year: int) -> int:
    """Return Global Payments Inc.'s share-based compensation expense for the
    provided fiscal year. The value is returned in whole US dollars
    (thousands not implied, i.e. 30,809 represents $30,809)."""
    return _query_single_value(
        "SELECT expense FROM share_based_compensation WHERE year = ?", (year,)
    )


def get_income_tax_benefit(year: int) -> int:
    """Return the income tax benefit associated with share-based compensation
    for the provided fiscal year. The value is returned in whole US dollars."""
    return _query_single_value(
        "SELECT benefit FROM income_tax_benefit WHERE year = ?", (year,)
    )


def calculate_effective_tax_rate(expense: int, tax_benefit: int) -> float:
    """Compute the effective tax rate (as a percentage) applied to the given
    share-based compensation expense and its related income tax benefit.

    The rate is rounded to one decimal place, matching the precision typically
    presented in annual reports. For example, inputs (30809, 9879) result in
    32.1 (percent)."""
    if expense == 0:
        raise ValueError("Expense cannot be zero when calculating a tax rate.")
    return round((tax_benefit / expense) * 100, 1)