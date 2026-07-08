import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

"""
tools_augmented.py
===================
A richer collection of helper functions ("tools") that provide *abstracted* access
to the augmented synthetic finance database created by
`synthetic_db_generator_augmented.py`.

All tools purposely shield the caller from raw SQL so that an LLM agent works
with higher-level financial concepts instead of database plumbing.  Several
utility functions are also included to foster multi-hop reasoning paths; some
of them are red-herrings that an agent *could* call but that are **not** needed
for the specific question at hand.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

#######################################################################
# Section 1 – Core retrieval helpers                                   #
#######################################################################

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper to run a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


#######################################################################
# Tool 1 – Monetary value retrieval                                    #
#######################################################################

def get_financial_item_amount(year: int, item: str, *, units: str = "billion") -> float:
    """
    Retrieve the amount associated with *item* in the specified *year* from the
    table `financial_statement_items`.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2011).
    item : str
        Line-item name, e.g. "receivables_collected", "revenue".
    units : {"million", "billion"} (keyword-only)
        Desired output units.  Values are stored in *millions* so a conversion
        is performed when `units == "billion"`.

    Returns
    -------
    float
        Amount expressed in the requested units.
    """
    rows = _query_db(
        """
        SELECT amount_million
        FROM financial_statement_items
        WHERE year = ? AND item = ?
        """,
        (year, item),
    )
    if not rows:
        raise ValueError(f"No data found for item '{item}' in year {year}.")

    amt_mil = rows[0][0]
    if units == "million":
        return float(amt_mil)
    elif units == "billion":
        return round(amt_mil / 1000.0, 1)
    else:
        raise ValueError("units must be either 'million' or 'billion'")


#######################################################################
# Tool 2 – Unit conversion                                              #
#######################################################################

def convert_million_to_billion(amount_million: float) -> float:
    """Convert *amount_million* (USD millions) to billions, rounded to 1-dp."""
    return round(amount_million / 1000.0, 1)


#######################################################################
# Tool 3 – Turnover assumption lookup                                   #
#######################################################################

def list_turnover_assumptions() -> List[Dict]:
    """
    Return *all* turnover assumptions as a list of dictionaries with keys:
        id, description, turns_per_year

    Useful for exploratory agents; not strictly required for the final answer.
    """
    rows = _query_db(
        "SELECT id, description, turns_per_year FROM turnover_assumptions ORDER BY id"
    )
    return [
        {"id": rid, "description": desc, "turns_per_year": tpy} for rid, desc, tpy in rows
    ]


def get_turnover_by_description(keyword: str) -> float:
    """
    Fetch a *single* turnover rate whose description contains the supplied
    *keyword* (case-insensitive).  If multiple candidates match, the one with
    the lowest id is returned.

    Example
    -------
    >>> get_turnover_by_description("railroad receivable")
    4.0
    """
    rows = _query_db(
        """
        SELECT turns_per_year
        FROM turnover_assumptions
        WHERE LOWER(description) LIKE '%' || LOWER(?) || '%'
        ORDER BY id
        LIMIT 1
        """,
        (keyword,),
    )
    if not rows:
        raise ValueError(f"No turnover assumption found containing '{keyword}'.")
    return float(rows[0][0])


#######################################################################
# Tool 4 – Cash-flow computation                                        #
#######################################################################

def compute_quarterly_cash_flow(annual_receivables_billion: float, turnover: float) -> float:
    """
    Calculate the cash inflow expected over *one quarter* given an annual
    receivables figure and a turnover (number of turns per year).

    The formula is straightforward:
        cash_inflow_q = annual_receivables_billion / turnover

    The result is rounded to one decimal place for reporting clarity.
    """
    if turnover <= 0:
        raise ValueError("turnover must be positive")
    return round(annual_receivables_billion / turnover, 1)


#######################################################################
# Tool 5 – Distractor: aggregated segment receivables (not needed)      #
#######################################################################

def get_total_segment_receivables(year: int, *, units: str = "million") -> float:
    """
    Return the *total* of all `segment_receivables` rows for the given *year*.
    This can mislead an agent because these figures do NOT necessarily tie
    directly to the consolidated receivable-collection number used in the
    target calculation.
    """
    rows = _query_db(
        "SELECT SUM(amount_million) FROM segment_receivables WHERE year = ?",
        (year,),
    )
    total_mil = rows[0][0] or 0.0
    if units == "million":
        return float(total_mil)
    elif units == "billion":
        return convert_million_to_billion(total_mil)
    else:
        raise ValueError("units must be either 'million' or 'billion'")