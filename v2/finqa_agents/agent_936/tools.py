import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # All tools connect to the same local db


def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper to run a read-only query against the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
#               PUBLIC TOOLS EXPOSED TO THE LANGUAGE MODEL
# ---------------------------------------------------------------------------

def get_revenue_segments(year: int) -> List[Tuple[str, int]]:
    """
    Retrieve every revenue segment for a given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2003).

    Returns
    -------
    List[Tuple[str, int]]
        A list of tuples – (segment_name, amount_in_millions).
    """
    query = """SELECT segment, amount_millions
               FROM revenue
               WHERE year = ?"""
    return _query_db(query, (year,))


def get_special_gains(year: int) -> List[Tuple[str, int]]:
    """
    Fetch all special one-off gains that affected the reported results for the
    specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2003).

    Returns
    -------
    List[Tuple[str, int]]
        A list of tuples – (description, gain_amount_in_millions).
    """
    query = """SELECT description, amount_millions
               FROM special_gains
               WHERE year = ?"""
    return _query_db(query, (year,))


def sum_amounts(amount_list: List[int]) -> int:
    """
    Utility tool: Sum a list of integer amounts.

    This tool deliberately exists to encourage multi-step reasoning: the agent
    may retrieve multiple numbers using other tools and then call this one to
    aggregate them.
    """
    return sum(amount_list)


def subtract(minuend: int, subtrahend: int) -> int:
    """
    Utility tool that performs a simple subtraction (minuend − subtrahend).

    Having an explicit arithmetic tool forces the agent to break the numerical
    reasoning into an additional step rather than performing mental maths in
    the scratchpad.
    """
    return minuend - subtrahend