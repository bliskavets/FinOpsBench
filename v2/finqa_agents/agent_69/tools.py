"""tools.py

High-level helper functions that expose *just enough* information for an agent to
compute the required accumulated amortisation balance at 31-Dec-2007.
Each function is an abstraction over the underlying SQLite database produced by
`synthetic_db_generator.py`.  Direct SQL access is **not** provided – the agent
must compose the available tools.

All monetary amounts returned by these tools are in *millions* of USD unless
explicitly stated otherwise in the docstring.
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper – resolve path to the synthetic DB.  We look in the current working
# directory for the default name produced by `synthetic_db_generator.py`.
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:  # noqa: D401
    """Return a read-only SQLite connection to the finance database."""

    target = Path(db_path) if db_path else _DEFAULT_DB_PATH
    if not target.exists():
        raise FileNotFoundError(
            f"Could not locate database file at '{target}'. Make sure "
            "`synthetic_db_generator.py` has been executed."
        )

    # Open in *read-only* mode to enforce the idea that tools only *read*.
    uri = f"file:{target}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
#  PUBLIC TOOLS
# ---------------------------------------------------------------------------


def get_accumulated_amortisation_balance(year: int) -> float:
    """Return the accumulated amortisation carrying amount for a given year-end.

    Parameters
    ----------
    year : int
        Financial statement year-end (e.g., 2005).

    Returns
    -------
    float
        Accumulated amortisation amount *in millions* of USD.
    """
    query = (
        "SELECT accumulated_thousand FROM intangible_assets "
        "WHERE year = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        row = cur.execute(query, (year,)).fetchone()

    if row is None:
        raise ValueError(f"No accumulated amortisation recorded for year {year}.")

    thousands: float = row[0]
    # Convert to millions.
    return thousands / 1_000.0


def get_annual_amortisation_expense(year: int) -> float:
    """Return the amortisation expense recorded / expected for *one* year.

    Parameters
    ----------
    year : int
        The fiscal year for which the amortisation charge is requested.

    Returns
    -------
    float
        Amortisation expense for the year *in millions* of USD.
    """
    query = (
        "SELECT amortisation_million FROM amortisation_schedule "
        "WHERE year = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        row = cur.execute(query, (year,)).fetchone()

    if row is None:
        raise ValueError(f"No amortisation expense found for year {year}.")

    return float(row[0])


def sum_amortisation_expenses(years: List[int]) -> float:
    """Return the total amortisation expense for a *list* of years.

    This helper forces the agent to understand that multiple numbers can be
    aggregated.
    """
    total = 0.0
    for y in years:
        total += get_annual_amortisation_expense(y)
    return total


def convert_thousand_to_million(amount_thousand: float) -> float:
    """Convert an amount expressed in *thousands* of USD to *millions* of USD."""
    return amount_thousand / 1_000.0
