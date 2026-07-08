import sqlite3
from pathlib import Path
from typing import Tuple

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# tools.py
# ---------------------------------------------------------------------------
# Each function in this file is a TOOL that can be invoked by the agentic
# runner.  Tools provide narrowly-scoped, human-readable operations that hide
# the underlying SQL details from the language model.  By combining several
# tools, the model can obtain the raw facts it needs and then transform those
# facts into the final answer.
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: Tuple) -> float:
    """Internal helper – execute *query* and return the first column of the first
    row as a float.  Raises if no row is returned.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH.resolve()} – did you run the "
            "synthetic_db_generator.py script?"
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for given parameters.")
        return float(row[0])


# ---------------------------------------------------------------------------
#   TOOL 1 – Retrieve cumulative shares repurchased (in millions of shares)
# ---------------------------------------------------------------------------

def get_total_shares_repurchased(as_of_date: str) -> float:  # noqa: D401
    """Return the cumulative number of shares (in *millions*) that have been
    repurchased under the programme **up to and including** *as_of_date*.

    Parameters
    ----------
    as_of_date : str
        Date in ISO-8601 format (YYYY-MM-DD)

    Returns
    -------
    float
        Total shares repurchased (millions)
    """
    query = (
        "SELECT shares_millions FROM repurchase_program_summary "
        "WHERE as_of_date = ? LIMIT 1"
    )
    return _fetch_single_value(query, (as_of_date,))


# ---------------------------------------------------------------------------
#   TOOL 2 – Retrieve cumulative cash spent (in billions of USD)
# ---------------------------------------------------------------------------

def get_total_cash_spent(as_of_date: str) -> float:  # noqa: D401
    """Return the cumulative amount of cash (in *billions* of USD) spent on
    share repurchases under the programme **up to and including** *as_of_date*.
    """
    query = (
        "SELECT cash_billions FROM repurchase_program_summary "
        "WHERE as_of_date = ? LIMIT 1"
    )
    return _fetch_single_value(query, (as_of_date,))


# ---------------------------------------------------------------------------
#   TOOL 3 – Compute the raw repurchase ratio (shares / cash)
# ---------------------------------------------------------------------------

def compute_repurchase_ratio(shares_millions: float, cash_billions: float) -> float:
    """Given *shares_millions* and *cash_billions*, return the raw ratio
    (shares per USD) on a **million-share / million-dollar** basis.  The caller
    can later scale the figure to a percentage, if desired.
    """
    if cash_billions == 0:
        raise ZeroDivisionError("Cash amount may not be zero.")
    cash_millions = cash_billions * 1_000  # convert Bn → Mn
    return shares_millions / cash_millions


# ---------------------------------------------------------------------------
#   TOOL 4 – Convert a ratio into a human-readable percentage string
# ---------------------------------------------------------------------------

def ratio_to_percentage_string(ratio: float, decimals: int = 1) -> str:
    """Return *ratio* as a percentage string with *decimals* decimal places.

    Example
    -------
    >>> ratio_to_percentage_string(0.013, 1)
    '1.3%'
    """
    pct_value = ratio * 100
    format_spec = f"{{:.{decimals}f}}%"
    return format_spec.format(pct_value)
