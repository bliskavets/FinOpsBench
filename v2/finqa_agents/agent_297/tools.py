import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Tools for analysing Entergy long-term debt maturities
# ---------------------------------------------------------------------------
# NOTE:  Every tool is an abstraction that hides the raw SQL from the agent.
#        Each tool is documented with a clear natural-language description so
#        that an LLM can decide when and how to use it.

DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Primitive data-access tools
# ---------------------------------------------------------------------------

def get_debt_maturity_for_year(year: int, db_path: str = DB_PATH_DEFAULT) -> int:
    """
    Return the long-term debt maturity amount (in thousands of dollars) for the
    specified calendar year.  If the year is not found, the function returns 0.

    Example usage:
        >>> get_debt_maturity_for_year(2012)
        3625459
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_thousands FROM debt_maturities WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        return row[0] if row else 0


def get_all_debt_maturities(db_path: str = DB_PATH_DEFAULT) -> List[Tuple[int, int]]:
    """
    Return ALL long-term debt maturity records as a list of tuples
    (year, amount_in_thousands), unsorted.

    Example return value:
        [(2009, 516019), (2010, 763036), ... ]
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year, amount_thousands FROM debt_maturities")
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Higher-level analytical helpers
# ---------------------------------------------------------------------------

def get_top_debt_maturities(limit: int = 2, db_path: str = DB_PATH_DEFAULT) -> List[Tuple[int, int]]:
    """
    Return the *limit* years with the highest debt maturity amounts, ordered
    from the largest amount to the next largest.  Each element in the list is
    a tuple (year, amount_in_thousands).

    Example (limit=2):
        [(2012, 3625459), (2011, 897367)]
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year, amount_thousands
            FROM debt_maturities
            ORDER BY amount_thousands DESC
            LIMIT ?
            """,
            (limit,),
        )
        return cur.fetchall()


def calculate_percent_higher(bigger: int, smaller: int, round_result: bool = True) -> float:
    """
    Given two numeric values (bigger and smaller), compute how many percent the
    bigger value exceeds the smaller one.  If *round_result* is True, the
    returned value is rounded to the nearest whole percent.

    Example:
        >>> calculate_percent_higher(100, 25)
        300.0
    """
    if smaller == 0:
        raise ValueError("The 'smaller' value must be non-zero for percentage calculation.")
    percent = (bigger - smaller) / smaller * 100.0
    return round(percent) if round_result else percent

# ---------------------------------------------------------------------------
# Convenience helper to format the final answer
# ---------------------------------------------------------------------------

def format_percent(value: float) -> str:
    """Return the percentage value formatted with a trailing percent sign."""
    # Ensure we have no floating point artefacts like 304.0 -> 304
    if value == int(value):
        return f"{int(value)}%"
    return f"{value}%"