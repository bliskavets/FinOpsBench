import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Low-level helper (kept private – NOT exposed as a tool)
# -----------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to execute a SELECT that returns a single value (float)."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Make sure synthetic_db_generator.py has been executed."
        )
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return float(row[0])

# -----------------------------------------------------------------------------
# Tools exposed to the agent
# -----------------------------------------------------------------------------

def get_investment_value(entity: str, year: int) -> float:
    """
    Retrieve the dollar value of a $100 investment (made 12/31/2005) in the
    specified entity as of the given year.

    Example usage:
        >>> get_investment_value("Masco", 2010)
        51.51
    """
    query = """
        SELECT value FROM investment_values
        WHERE entity = ? AND year = ?
    """
    result = _fetch_single_value(query, (entity, year))
    if result is None:
        raise ValueError(f"No record for entity='{entity}', year={year} in the database.")
    return result


def compute_percentage_return(start_value: float, end_value: float) -> float:
    """
    Compute the cumulative percentage return given starting and ending values.

    The formula applied is: (end_value - start_value) / start_value * 100
    A negative value indicates a loss.
    """
    if start_value == 0:
        raise ZeroDivisionError("Start value cannot be zero when computing return.")
    return (end_value - start_value) / start_value * 100.0


def format_as_percent(value: float, precision: int = 2) -> str:
    """
    Format a numeric value as a percentage string with the specified precision.

    Example:
        >>> format_as_percent(-48.4899)
        '-48.49%'
    """
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(value)

# A list of tool callables so external orchestrators can introspect easily.
ALL_TOOLS = [
    get_investment_value,
    compute_percentage_return,
    format_as_percent,
]
