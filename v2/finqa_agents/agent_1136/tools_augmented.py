import sqlite3
from typing import List, Optional

# -----------------------------------------------------------------------------
# Configuration – where the augmented synthetic DB is expected to live after
# running synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
DB_FILE = "synthetic_finance.db"


# -----------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# -----------------------------------------------------------------------------

def _fetchall(sql: str, params: tuple = ()) -> List[sqlite3.Row]:
    """Run a SELECT and return all rows (each row is a tuple)."""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone_int(sql: str, params: tuple = ()) -> Optional[int]:
    """Utility SELECT that is expected to return a single row / single INT col."""
    rows = _fetchall(sql, params)
    if not rows:
        return None
    return rows[0][0]


# -----------------------------------------------------------------------------
# PUBLIC TOOLS – these are the functions that an autonomous agent will be able
# to call.  Each tool has a descriptive name and a concise docstring so that the
# agent can decide whether to employ it in its reasoning chain.
# -----------------------------------------------------------------------------

def list_cta_components_for_year(year: int) -> List[str]:
    """Return the *distinct* component codes that exist in the CTA data for
    the given fiscal year.  This may include components that are irrelevant to
    the final answer (e.g. 'beginning_balance', 'misc_component')."""
    sql = (
        """
        SELECT DISTINCT component_code
        FROM cta_quarterly
        JOIN years ON years.id = cta_quarterly.year_id
        WHERE years.fiscal_year = ?
        """
    )
    rows = _fetchall(sql, (year,))
    return [r[0] for r in rows]


def get_quarterly_amounts(year: int, component_code: str) -> List[int]:
    """Return a list with the *amount* recorded for each quarter (Q1..Q4) for
    the specified component in the designated fiscal year.

    Missing quarters will *not* be returned; the calling agent must handle such
    cases.  Amounts are expressed in *thousands* and can be positive or
    negative."""
    sql = (
        """
        SELECT amount
        FROM cta_quarterly
        JOIN years ON years.id = cta_quarterly.year_id
        WHERE years.fiscal_year = ?
          AND component_code = ?
        ORDER BY quarter
        """
    )
    rows = _fetchall(sql, (year, component_code))
    return [r[0] for r in rows]


def get_yearly_component_total(year: int, component_code: str) -> int:
    """Return the *total* amount for a given component aggregated across all
    four quarters of the provided fiscal year.

    Args:
        year: Fiscal year, e.g. 2011.
        component_code: One of the codes that can be discovered through
            `list_cta_components_for_year`.
    Returns:
        Signed integer total (thousands).  Raises ValueError if the component
        does not exist for the chosen year."""
    sql = (
        """
        SELECT SUM(amount)
        FROM cta_quarterly
        JOIN years ON years.id = cta_quarterly.year_id
        WHERE years.fiscal_year = ?
          AND component_code = ?
        """
    )
    total = _fetchone_int(sql, (year, component_code))
    if total is None:
        raise ValueError(
            f"No data found for component '{component_code}' in fiscal year {year}"
        )
    return total


def absolute_value(number: int) -> int:
    """Return the absolute value of *number*.  Provided as a separate tool so
    that an agent can explicitly reason about magnitudes rather than signs."""
    return abs(number)


def compare_absolute(first: int, second: int) -> bool:
    """Compare the *absolute magnitudes* of two integers.

    Returns True if |first| is strictly greater than |second|, else False."""
    return abs(first) > abs(second)


def bool_to_yes_no(flag: bool) -> str:
    """Convert a boolean value to the string literal 'yes' or 'no' (lower-case)."""
    return "yes" if flag else "no"

# -----------------------------------------------------------------------------
# Additional noisy tools (not required for the optimal solution but present to
# increase the branching factor of the problem space).
# -----------------------------------------------------------------------------

def total_stock_cash_spent(year: int) -> int:
    """Return the total *cash_spent* on stock repurchases in the specified year.
    This information is *not* required for answering the CTA question but is
    exposed to potentially distract an agent that explores the DB."""
    sql = (
        """
        SELECT SUM(cash_spent)
        FROM stock_repurchases
        JOIN years ON years.id = stock_repurchases.year_id
        WHERE years.fiscal_year = ?
        """
    )
    result = _fetchone_int(sql, (year,))
    return 0 if result is None else result
