import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _query_single_value(query: str, params: tuple) -> Union[int, None]:
    """Internal helper to run a query that returns a single scalar value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        res = cur.fetchone()
    return res[0] if res is not None else None


# ---------------------- Public tools for the agent ---------------------- #

def get_number_of_communities(category: str) -> int:
    """
    Retrieve the number of apartment communities for a given category.

    Parameters
    ----------
    category : str
        The type of community grouping. Typical values are
        "consolidated", "unconsolidated", or "total".

    Returns
    -------
    int
        The integer count of communities that fall under the requested
        category. If the category does not exist, the function returns 0.
    """
    result = _query_single_value(
        "SELECT communities FROM community_summary WHERE LOWER(category)=LOWER(?)",
        (category,),
    )
    return int(result) if result is not None else 0


def calculate_percentage(part: int, whole: int, precision: int = 2) -> str:
    """
    Calculate a percentage value given a numerator and denominator.

    This helper is intentionally separated from the database-access tool so
    that an agent must combine outputs from multiple tools to arrive at the
    final answer.

    Parameters
    ----------
    part : int
        The numerator in the percentage calculation.
    whole : int
        The denominator in the percentage calculation.
    precision : int, optional
        Number of decimal places to include (default is 2).

    Returns
    -------
    str
        The formatted percentage string, e.g. "55.13%".
    """
    if whole == 0:
        return "0%"
    percentage = round(part / whole * 100, precision)
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(percentage)


# A decoy tool that looks useful but is not required to answer the current question.

def get_number_of_units(category: str) -> int:
    """
    Retrieve the number of apartment units for a given category. This data is
    *not* necessary for the current question, but serves as an additional
    utility that an agent might mistakenly explore.
    """
    result = _query_single_value(
        "SELECT units FROM community_summary WHERE LOWER(category)=LOWER(?)",
        (category,),
    )
    return int(result) if result is not None else 0
