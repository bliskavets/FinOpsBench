import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Tool Layer (initial version)
# ---------------------------------------------------------------------------
# These helper functions are the ONLY surface that an agent will be able to
# call.  No raw SQL access is exposed.  Every function below corresponds to a
# single "tool call" from the agent’s perspective.
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a readonly SQLite connection to the synthetic database."""
    # Note: `check_same_thread=False` allows the same connection to be reused
    # across different threads if an agent implementation spawns them.
    conn = sqlite3.connect(str(_DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Primary domain-specific tools
# ---------------------------------------------------------------------------

def get_rental_expense(year: int) -> Optional[int]:
    """
    Retrieve the company rental expense for a given calendar year.

    Parameters
    ----------
    year : int
        Fiscal year for which the rental expense (in USD millions) is needed.

    Returns
    -------
    Optional[int]
        The rental expense expressed in millions of dollars.  Returns ``None``
        if the year is absent from the database.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT expense_million FROM rental_expenses WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        return None if row is None else int(row["expense_million"])


def list_available_expense_years() -> List[int]:
    """
    Return a list of all fiscal years for which rental-expense information is
    stored in the system.
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT year FROM rental_expenses ORDER BY year ASC;")
        return [int(r["year"]) for r in cur.fetchall()]


# ---------------------------------------------------------------------------
# Generic mathematical helper tools
# ---------------------------------------------------------------------------

def percentage_change(from_value: float, to_value: float) -> float:
    """
    Compute the percentage change between two numeric values.

    Formula used::

        (to_value - from_value) / from_value * 100

    The result is *not* rounded; the caller can decide on formatting.
    """
    if from_value == 0:
        raise ValueError("Cannot compute percentage change from a base of 0.")
    return (to_value - from_value) / from_value * 100.0


# ---------------------------------------------------------------------------
# Composite convenience – bridges multiple hops for the agent (optional)
# ---------------------------------------------------------------------------

def rental_expense_change(year_start: int, year_end: int) -> float:
    """
    Convenience wrapper that internally combines `get_rental_expense` and
    `percentage_change` to yield the % change in rental expenses between two
    years.  This is *technically* a single hop, but agents can also decide to
    call the two lower-level tools themselves if they wish.
    """
    start_val = get_rental_expense(year_start)
    end_val = get_rental_expense(year_end)

    if start_val is None or end_val is None:
        raise ValueError("Requested year(s) not present in the database.")

    return percentage_change(start_val, end_val)
