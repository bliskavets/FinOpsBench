import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# TOOLING LAYER FOR THE BLACKROCK SCENARIO
# ---------------------------------------------------------------------------
# These tools expose *business-level* operations that an LLM agent can call.
# They deliberately hide raw SQL access so that the agent must reason about
# which tool(s) to pick and in which order.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"

# ---------------------------- Helper utilities -----------------------------

def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Internal helper – executes the query and returns a single row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row

# ----------------------------- Exposed tools -------------------------------

def get_gaap_nonoperating_income(year: int) -> float:
    """
    Retrieve the GAAP non-operating income (or expense – can be negative) for a
    given fiscal year.

    Parameters
    ----------
    year : int
        The calendar year of interest.

    Returns
    -------
    float
        The amount in **millions of USD**. Positive numbers represent income;
        negative numbers represent expense.
    """
    row = _fetch_one(
        "SELECT amount_millions FROM gaap_nonoperating_income WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"No GAAP non-operating income data found for {year}.")
    return float(row[0])


def list_tax_benefits(year: int) -> List[Tuple[str, float]]:
    """
    List all tax benefit entries recorded for a particular year.

    Parameters
    ----------
    year : int
        The calendar year to inspect.

    Returns
    -------
    List[Tuple[str, float]]
        A list of `(description, amount_millions)` tuples.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT description, amount_millions FROM tax_benefits WHERE year = ?;",
            (year,),
        )
        rows = cur.fetchall()
    if not rows:
        raise ValueError(f"No tax benefit entries found for {year}.")
    return [(desc, float(amt)) for desc, amt in rows]


def compute_ratio_percentage(numerator: float, denominator: float) -> str:
    """
    Compute `numerator / denominator` and express the result as a percentage
    string with one decimal place (e.g., "41.4%").

    Raises a `ZeroDivisionError` if `denominator` is zero.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    pct = (numerator / denominator) * 100.0
    return f"{pct:.1f}%"