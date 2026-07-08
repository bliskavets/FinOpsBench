import sqlite3
from pathlib import Path
from typing import List, Union

# Path to the augmented SQLite database – the generator always writes here
DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Low-level helpers (internal – not exposed as tools)
###############################################################################

def _query_rows(query: str, params: tuple = ()) -> List[tuple]:
    """Execute a SELECT that is expected to return *multiple* rows and return the
    raw rows.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    if not rows:
        raise ValueError("Query returned no rows – please double-check the inputs.")
    return rows


def _query_single_value(query: str, params: tuple = ()) -> Union[int, float]:
    """Execute a SELECT that is expected to return a single scalar value (first
    column of the first row)."""
    rows = _query_rows(query, params)
    return rows[0][0]


def _segment_id(segment_name: str) -> int:
    """Translate a human friendly segment name (case-insensitive) into its DB id."""
    return int(
        _query_single_value(
            "SELECT segment_id FROM segments WHERE lower(name) = lower(?)", (segment_name,)
        )
    )

###############################################################################
# Public tools – these are visible to the agent
###############################################################################


def get_segment_quarterly_operating_income(segment_name: str, year: int) -> List[float]:
    """Return a list with the four quarterly operating income figures (in
    thousands of dollars) for the requested segment and year.

    Example
    -------
    get_segment_quarterly_operating_income("north america", 2016)
      -> [90000.0, 100000.0, 120000.0, 98424.0]
    """
    s_id = _segment_id(segment_name)
    rows = _query_rows(
        """
        SELECT quarter, operating_income_thousands
        FROM segment_operating_income_q
        WHERE segment_id = ? AND year = ?
        ORDER BY quarter
        """,
        (s_id, year),
    )
    # Ensure we always return exactly four quarters (could raise if data is corrupt)
    if len(rows) != 4:
        raise ValueError("Expected 4 quarters but got %d for %s %s" % (len(rows), segment_name, year))
    return [float(val) for (_, val) in rows]


def get_consolidated_quarterly_operating_income(year: int) -> List[float]:
    """Return the consolidated (company-wide) quarterly operating income figures
    (thousands of dollars) for the given year as a list of four numbers."""
    rows = _query_rows(
        """
        SELECT quarter, operating_income_thousands
        FROM consolidated_operating_income_q
        WHERE year = ?
        ORDER BY quarter
        """,
        (year,),
    )
    if len(rows) != 4:
        raise ValueError("Expected 4 quarters but got %d for consolidated %s" % (len(rows), year))
    return [float(val) for (_, val) in rows]


def sum_numbers(values: List[float]) -> float:
    """Return the arithmetic sum of the provided list of numbers.

    This is intentionally provided as a separate tool so that an agent must
    perform an extra step (aggregation) instead of receiving pre-summed data.
    """
    if not isinstance(values, list):
        raise TypeError("sum_numbers expects a list of floats")
    return float(sum(values))


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return the percentage `part / whole * 100` formatted with the desired number
    of decimal places followed by a percent sign.
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero in percentage calculation.")
    pct = (part / whole) * 100.0
    return f"{pct:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Distractor / non-essential tools (they add noise to the action space)
# ---------------------------------------------------------------------------

def get_segment_quarterly_revenue(segment_name: str, year: int) -> List[float]:
    """Return quarterly *revenue* figures (in thousands) for the given segment & year.
    Not required for answering the current question, but may mislead an agent."""
    s_id = _segment_id(segment_name)
    rows = _query_rows(
        """
        SELECT quarter, revenue_thousands
        FROM segment_revenues_q
        WHERE segment_id = ? AND year = ?
        ORDER BY quarter
        """,
        (s_id, year),
    )
    return [float(val) for (_, val) in rows]


def get_segment_quarterly_marketing_expense(segment_name: str, year: int) -> List[float]:
    """Return quarterly marketing expenses (in thousands) for the given segment & year.
    Serves as additional noise."""
    s_id = _segment_id(segment_name)
    rows = _query_rows(
        """
        SELECT quarter, expense_thousands
        FROM marketing_expenses_q
        WHERE segment_id = ? AND year = ?
        ORDER BY quarter
        """,
        (s_id, year),
    )
    return [float(val) for (_, val) in rows]
