import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

###############################
# Low-level helpers (internal)#
###############################

def _fetch_one(query: str, params: Tuple = ()):
    """Execute a query that is expected to return a single row / single value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

####################
# Public tool APIs #
####################

def list_contractual_obligation_categories() -> List[str]:
    """
    Return a list of all contractual-obligation categories that exist in the database.
    This is useful if you are not sure about the exact wording of a category name.
    """
    rows = _fetch_one("SELECT GROUP_CONCAT(category, '||') FROM contractual_obligations WHERE category != 'total'")
    if rows and rows[0]:
        return rows[0].split('||')
    return []


def get_total_for_category(category_name: str) -> float:
    """
    Given a category name (case-insensitive), return the TOTAL dollar amount (in millions)
    listed for that category in the contractual obligations schedule.
    Example: get_total_for_category("pension and post-retirement obligations") ➜ 66.0
    """
    row = _fetch_one(
        """SELECT total FROM contractual_obligations WHERE lower(category)=lower(?)""",
        (category_name,),
    )
    if row is None or row[0] is None:
        raise ValueError(f"Category '{category_name}' not found in database")
    return float(row[0])


def get_overall_contractual_obligations_total() -> float:
    """
    Return the TOTAL of ALL contractual obligations (i.e., the figure that appears in
    the row labelled 'total').
    """
    row = _fetch_one("SELECT total FROM contractual_obligations WHERE category = 'total'")
    if row is None or row[0] is None:
        raise RuntimeError("Aggregate total row not found in database")
    return float(row[0])


def calculate_percentage(part: float, whole: float, round_to: int = 0) -> str:
    """
    Calculate the percentage = part / whole * 100.
    Parameters
    ----------
    part : float
        Numerator.
    whole : float
        Denominator.
    round_to : int, default 0
        Number of decimal places to round to (0 for nearest integer).
    Returns
    -------
    str
        Percentage formatted as a string with a trailing '%' sign, e.g., "11%".
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage")
    percentage = round(part / whole * 100, round_to)
    # Ensure we drop any superfluous decimal portion when round_to == 0
    if round_to == 0:
        percentage = int(percentage)
    return f"{percentage}%"