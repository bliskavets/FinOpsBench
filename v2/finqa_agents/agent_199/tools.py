import os
import sqlite3
from functools import lru_cache

"""
A minimal yet multi-step toolset that allows an agent to compute liquidity ratios
from the synthetic contractual-cash-obligations database created in
``synthetic_db_generator.py``.  Only abstractions are exposed – there is no raw
SQL access.

The question that will ultimately be asked is:
    "What percent of the total contractual cash obligations are due within the
     first year?"

An agent will have to:
1. Obtain the aggregate amount of contractual cash obligations (the denominator)
   via a tool call.
2. Obtain the portion of those obligations that mature in less than one year
   (the numerator) via another tool call.
3. Feed the two numeric values into a helper tool that converts them into a
   human-readable percentage string (rounded to the nearest whole percent).
The separation of concerns across three tools makes the search space larger and
forces at least a two-hop reasoning trajectory.
"""

# The location of the SQLite DB can be overridden by an environment variable so
# that unit tests or different stages of the pipeline can place the DB wherever
# they like without rewriting the tools.
_DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal helpers – *not* exposed to the agent directly                      #
###############################################################################

@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Return a cached SQLite connection to the synthetic database."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Expected SQLite database at '{_DB_PATH}' – did you generate it?"
        )
    # We open the DB in read-only mode to guard against accidental writes.
    # URI syntax: https://www.sqlite.org/uri.html
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_single_value(category: str, column: str) -> float:
    """Fetch a single numeric value (in millions of USD) from the DB.

    Parameters
    ----------
    category: str
        The textual category in the `contractual_cash_obligations` table
        (e.g. "total contractual cash obligations", "long-term debt", …).
    column: str
        The maturity-bucket column to retrieve (e.g. "total",
        "less_than_1_year", etc.).
    """
    allowed_columns = {
        "total",
        "less_than_1_year",
        "between_1_and_3_years",
        "between_4_and_5_years",
        "over_5_years",
    }
    if column not in allowed_columns:
        raise ValueError(f"Invalid column '{column}'. Allowed: {sorted(allowed_columns)}")

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT {column}
        FROM contractual_cash_obligations
        WHERE lower(category) = lower(?)
        LIMIT 1;
        """,
        (category,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No record found for category '{category}'.")
    return float(row[0])

###############################################################################
# Public tools – these are the only functions an agent can call               #
###############################################################################

def get_total_contractual_cash_obligations() -> float:
    """Return the TOTAL contractual cash obligations outstanding (in millions)."""
    return _fetch_single_value("total contractual cash obligations", "total")


def get_contractual_cash_due_within_one_year() -> float:
    """Return the amount of contractual cash obligations maturing in <1 year (in millions)."""
    return _fetch_single_value("total contractual cash obligations", "less_than_1_year")


def compute_percentage(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Compute a percentage as a human-readable string.

    The function performs `(numerator / denominator) * 100` and rounds to the
    specified number of decimal places (default: *nearest whole percent*).

    Examples
    --------
    >>> compute_percentage(50, 200)
    '25%'
    >>> compute_percentage(1, 3, round_to=2)
    '33.33%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator may not be zero when computing a percentage.")

    pct = (numerator / denominator) * 100
    pct_rounded = round(pct, round_to)
    # Ensure no trailing '.0' for whole numbers.
    if round_to == 0:
        pct_str = f"{int(pct_rounded)}%"
    else:
        pct_str = f"{pct_rounded:.{round_to}f}%"
    return pct_str

###############################################################################
# A couple of *decoy* tools that are not needed for the correct answer.       #
###############################################################################

def list_obligation_categories():
    """Return a list of all obligation categories present in the database.

    This tool is *not required* to answer the target question but is provided
    to enlarge the tool space and potentially distract less robust agents.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM contractual_cash_obligations;")
    return [row[0] for row in cur.fetchall()]


def get_long_term_debt_due_within_one_year() -> float:
    """Return the amount of *long-term debt* maturing in <1 year (in millions).

    This value is not relevant for the asked percentage but may entice an
    agent into a wrong denominator if it confuses *category-specific* with
    *aggregate* figures.
    """
    return _fetch_single_value("long-term debt", "less_than_1_year")

# The tools that should be exposed to the agent. The surrounding evaluation
# harness (e.g. smol-agents) will use this list to discover callable tools.
__all__ = [
    "get_total_contractual_cash_obligations",
    "get_contractual_cash_due_within_one_year",
    "compute_percentage",
    "list_obligation_categories",
    "get_long_term_debt_due_within_one_year",
]