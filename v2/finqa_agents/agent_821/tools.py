import os
import sqlite3
from typing import List, Union

# Default location of the sqlite DB that is produced by synthetic_db_generator.py.
_DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Helper utilities (internal – not presented as tools to the language model) #
###############################################################################

def _get_connection(db_path: str = _DEFAULT_DB_PATH):
    if not os.path.isfile(db_path):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{db_path}'. Make sure "
            "to run synthetic_db_generator.py beforehand or provide a correct "
            "path via the SYNTHETIC_FINANCE_DB environment variable."
        )
    return sqlite3.connect(db_path)

############################################
# TOOLS EXPOSED TO THE AGENT (LLM) STARTS  #
############################################

def list_income_tax_benefit_years() -> List[int]:
    """
    Return a list of fiscal years for which the metric “income tax benefit
    realized” is available in the database.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM option_pricing_grants ORDER BY year ASC;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_income_tax_benefit_realized(year: Union[int, str]) -> float:
    """
    Given a fiscal year (e.g., 2018), return the numeric amount of the
    corresponding “income tax benefit realized”.
    If the year is not found, an exception is raised.
    """
    year = int(year)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT income_tax_benefit_realized FROM option_pricing_grants WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year {year} not present in the database.")
    return float(row[0])


def sum_income_tax_benefits(years: List[Union[int, str]]) -> float:
    """
    Return the sum of the “income tax benefit realized” metric for a collection
    of fiscal years provided as a list.  Years that are not present in the
    database will be ignored.
    """
    if not years:
        return 0.0
    years_int = [int(y) for y in years]
    placeholders = ",".join(["?"] * len(years_int))
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        f"SELECT SUM(income_tax_benefit_realized) FROM option_pricing_grants WHERE year IN ({placeholders});",
        years_int,
    )
    result = cur.fetchone()[0]
    conn.close()
    return float(result or 0.0)

############################################
#            TOOLS END                    #
############################################