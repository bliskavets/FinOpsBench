import os
import sqlite3
from typing import List, Tuple, Union

# -----------------------------------------------------------------------------
# Helper – obtain path to the SQLite DB.  The path can be overridden through
# the environment variable `SYNTHETIC_DB_PATH` (useful in the evaluation infra).
# -----------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # The URI flag `mode=ro` opens the DB in read-only mode which is safer for tools.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# Tools available to the agent
# -----------------------------------------------------------------------------

def list_goodwill_balance_years() -> List[int]:
    """Return a sorted list of years for which the carrying value of goodwill is stored."""
    with _get_connection() as conn:
        cursor = conn.execute("SELECT year FROM goodwill_balances ORDER BY year;")
        years = [row[0] for row in cursor.fetchall()]
    return years


def fetch_goodwill_balance_by_year(year: int) -> int:
    """Return the goodwill carrying value (in whole dollars) for the specified year.
    Raises ValueError if the year is not found.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT carrying_value FROM goodwill_balances WHERE year = ?;", (year,)
        )
        row = cursor.fetchone()
    if row is None:
        raise ValueError(f"No goodwill balance found for year {year}.")
    return row[0]


def compute_percentage_change(start_value: Union[int, float], end_value: Union[int, float]) -> int:
    """Compute the percentage change from *start_value* to *end_value* and round
    the result to the nearest whole number.  The returned value can be negative.
    Example: start=100, end=110  -> returns 10 (i.e., +10%).
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing percentage change.")
    change_fraction = (end_value - start_value) / start_value
    return round(change_fraction * 100)


# -----------------------------------------------------------------------------
# A distractor tool (not needed for the final answer but present in the toolbox)
# -----------------------------------------------------------------------------

def get_total_impairment_loss(year: int) -> Tuple[int, str]:
    """Return a dummy impairment loss amount and a description string for the given year.
    This tool is intentionally **not** useful for answering the current question,
    but its presence may mislead naive agents into unnecessary calls.
    """
    # For step-3 environment we supply static placeholder values.
    dummy_values = {
        2011: (0, "No impairment losses recorded in 2011."),
        2012: (0, "No impairment losses recorded in 2012."),
        2013: (142_400_000, "Impairment recognised due to exit of market-making unit.")
    }
    return dummy_values.get(year, (0, "Impairment data unavailable for the requested year."))