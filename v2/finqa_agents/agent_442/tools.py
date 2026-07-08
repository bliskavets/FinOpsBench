import sqlite3
from pathlib import Path
from typing import Dict, Tuple

_DB_PATH = Path("synthetic_finance.db")

###########################################################################
# Tool 1
###########################################################################

def get_financing_obligation_components(year: int) -> Dict[str, float]:
    """
    Retrieve the short-term and long-term portions (in millions of USD) of the
    financing obligation recorded for a given calendar year.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g. 2017).

    Returns
    -------
    dict
        A dictionary with two keys:
            "short_term_million" – short-term portion in millions
            "long_term_million"  – long-term portion in millions

    Example
    -------
    >>> get_financing_obligation_components(2017)
    {"short_term_million": 1.9, "long_term_million": 37.7}
    """
    conn = sqlite3.connect(_DB_PATH)
    cursor = conn.execute(
        """
        SELECT short_term_million, long_term_million
        FROM   FinancingObligations
        WHERE  year = ?
        """,
        (year,),
    )
    row = cursor.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No financing-obligation record found for year {year}.")

    short_term, long_term = row
    return {
        "short_term_million": short_term,
        "long_term_million": long_term,
    }

###########################################################################
# Tool 2
###########################################################################

def calculate_total_from_components(short_term_million: float, long_term_million: float) -> float:
    """
    Compute the total financing obligation (in millions of USD) from its
    short-term and long-term components.

    This is a purely arithmetic helper that purposefully forces the reasoning
    to be split into multiple hops: an agent must first fetch the components
    (via `get_financing_obligation_components`) and then use this tool to
    compute the aggregate amount.
    """
    if short_term_million is None or long_term_million is None:
        raise ValueError("Both short-term and long-term amounts must be provided.")

    return round(float(short_term_million) + float(long_term_million), 2)
