import sqlite3
from pathlib import Path
from typing import List, Union, Any

"""
tools_augmented.py
------------------
A richer collection of tools that operate on the *augmented* synthetic_finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

The public surface intentionally breaks the retrieval of key inputs (capital
spending, free cash flow) into multiple hops so that an agent has to compose
several tool calls rather than fetching the final answer in a single step.

All doc-strings follow the smol-agents convention: first line = short human
readable name; subsequent lines explain usage.
"""

###############################################################################
# Internal helpers – *NOT* exposed as tools                                   #
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _run_query(sql: str, params: tuple = ()) -> List[tuple]:
    """Execute a read-only SQL query against the SQLite DB and return all rows."""
    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


###############################################################################
# Public tools                                                                #
###############################################################################

# ---------------------------------------------------------------------------
# Metric-level access tools
# ---------------------------------------------------------------------------

def get_metric_value(year: int, metric_code: str) -> float:
    """Retrieve a numeric metric for a given year.
    Inputs:  year (e.g. 2007), metric_code (e.g. "free_cash_flow").
    Output:  the value stored in millions as a float.
    Raises    ValueError if the (year, metric) combination does not exist.
    """
    rows = _run_query(
        """
        SELECT mv.value
          FROM metric_value mv
     JOIN financial_year fy  ON fy.id  = mv.year_id
     JOIN metric        m   ON m.id   = mv.metric_id
         WHERE fy.year = ? AND m.code = ?
        """,
        (year, metric_code),
    )
    if not rows:
        raise ValueError(f"Metric '{metric_code}' for year {year} not found.")
    return float(rows[0][0])


# ---------------------------------------------------------------------------
# Capital-spending (cap-ex) drill-down tools
# ---------------------------------------------------------------------------

def list_capex_segments(year: int) -> List[str]:
    """List cap-ex reporting segments for a given year.
    Returns: a list of strings such as ["growth_projects", "maintenance"].
    """
    rows = _run_query(
        """
        SELECT DISTINCT segment
          FROM capex_breakdown cb
     JOIN financial_year fy ON fy.id = cb.year_id
         WHERE fy.year = ?
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_capex_for_segment(year: int, segment: str) -> float:
    """Retrieve cap-ex spending for a specific segment and year.
    Input:  year (int), segment name returned by list_capex_segments().
    Output: spending as a *negative* float (cash outflow).
    """
    rows = _run_query(
        """
        SELECT spending
          FROM capex_breakdown cb
     JOIN financial_year fy ON fy.id = cb.year_id
         WHERE fy.year = ? AND cb.segment = ?
        """,
        (year, segment),
    )
    if not rows:
        raise ValueError(f"No cap-ex entry for segment '{segment}' in {year}.")
    return float(rows[0][0])


# ---------------------------------------------------------------------------
# Generic maths helpers – let the agent chain calls instead of mental maths
# ---------------------------------------------------------------------------

def add_numbers(a: Union[int, float], b: Union[int, float]) -> float:
    """Add two numbers and return the result as float."""
    return float(a) + float(b)


def sum_numbers(numbers: List[Union[int, float]]) -> float:
    """Sum a list of numeric values and return the total as float."""
    return float(sum(numbers))


def absolute_value(value: Union[int, float]) -> float:
    """Return the absolute (non-negative) value of the supplied number."""
    return abs(float(value))


def round_to_nearest_million(value: Union[int, float]) -> int:
    """Round a value to the nearest whole million (standard Python rounding)."""
    return int(round(float(value)))


# ---------------------------------------------------------------------------
# Decoy / supplementary tools (not required for the correct answer)
# ---------------------------------------------------------------------------

def get_exchange_rate(year: int, pair: str) -> float:
    """Fetch historical FX rate.
    Inputs: year (e.g. 2007), currency pair string like "EUR/USD".
    Output: mid-market rate as float. Not relevant to the main question but may
    be helpful for other analyses.
    """
    rows = _run_query(
        """
        SELECT er.rate
          FROM exchange_rates er
     JOIN financial_year fy ON fy.id = er.year_id
         WHERE fy.year = ? AND er.pair = ?
        """,
        (year, pair),
    )
    if not rows:
        raise ValueError(f"Exchange rate for {pair} in {year} not found.")
    return float(rows[0][0])


def get_total_loan_commitments(year: int) -> float:
    """Return the total committed loan facilities for a given year.
    Sums all rows in loan_agreements for the specified year.
    """
    rows = _run_query(
        """
        SELECT SUM(amount)
          FROM loan_agreements la
     JOIN financial_year fy ON fy.id = la.year_id
         WHERE fy.year = ?
        """,
        (year,),
    )
    total = rows[0][0]
    if total is None:
        raise ValueError(f"No loan data for year {year}.")
    return float(total)