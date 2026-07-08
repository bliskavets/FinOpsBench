import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # all tools assume the DB is in the working dir under this name

###########################
# Low-level internal util #
###########################

def _fetch_single_value(metric: str, year: int) -> float:
    """Internal helper that returns the numeric *value* stored in the DB for the
    given metric & year.  It raises if the row does not exist.  NOT EXPOSED AS A TOOL."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM stock_compensation_metrics WHERE metric = ? AND year = ?;",
            (metric, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No value found for metric '{metric}' in year {year}.")
        return row[0]
    finally:
        conn.close()

#################
# Public tools  #
#################

def list_years_with_tax_benefit() -> List[int]:
    """Return a chronologically sorted list of years for which a tax‐benefit figure
    exists in the database.  Example return: [2007, 2008, 2009]."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT DISTINCT year FROM stock_compensation_metrics WHERE metric = 'tax_benefit' ORDER BY year ASC;"
        )
        years = [row[0] for row in cur.fetchall()]
        if not years:
            raise ValueError("No tax benefit years found in the DB – data error.")
        return years
    finally:
        conn.close()


def get_tax_benefit_for_year(year: int) -> float:
    """Return the tax-benefit amount (in millions) for the supplied fiscal year."""
    return _fetch_single_value("tax_benefit", year)


def calculate_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of the provided numeric list rounded to two
    decimal places.  This is a pure-python utility with no DB access."""
    if not numbers:
        raise ValueError("Cannot calculate an average of an empty list.")
    return round(sum(numbers) / len(numbers), 2)