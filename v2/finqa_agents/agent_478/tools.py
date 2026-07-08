import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# tools.py – UTILITY FUNCTIONS AVAILABLE TO THE AGENT
# ---------------------------------------------------------------------------
# Each function wraps a concrete, well-defined information need so the agent
# does not have to write SQL directly.  The database that backs these helpers
# is created by `synthetic_db_generator.py` (or its augmented counterpart) and
# lives in `synthetic_finance.db` by default.
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite database.

    The connection is opened in "uri" mode with query parameter `mode=ro` so
    that an agent cannot mutate the database even if it tries.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH.resolve()}', but it does not exist."
        )

    # The `?mode=ro` query param makes the DB read-only.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# DATA-ACCESS TOOLS (single-hop information retrieval)
# ---------------------------------------------------------------------------

def get_amount_for_category(report_date: str, category: str) -> float:
    """Return the dollar amount (in millions) for the given category on the specified reporting date.

    Parameters
    ----------
    report_date : str
        Date in ISO format, e.g. "2007-12-31".
    category : str
        Category label exactly as stored in the DB, e.g. "due in one year or less".

    Returns
    -------
    float
        The numeric amount (millions of USD).  Raises a `ValueError` if the
        category/date pair is not found.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM   marketable_securities
            WHERE  report_date = ?
              AND  LOWER(category) = LOWER(?)
            LIMIT 1;
            """,
            (report_date, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No amount found for category '{category}' on date '{report_date}'."
            )
        return float(row[0])


def list_categories(report_date: str) -> List[str]:
    """Return a list of all categories that exist for the specified report date."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT category
            FROM   marketable_securities
            WHERE  report_date = ?
            ORDER BY category;
            """,
            (report_date,),
        )
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# COMPUTATION/UTILITY TOOLS (second hop)
# ---------------------------------------------------------------------------

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part / whole` expressed as a percentage string rounded to `decimals` places.

    Example
    -------
    >>> calculate_percentage(2, 8)
    '25.0%'
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` must be non-zero when calculating a percentage.")
    percent = (part / whole) * 100
    format_spec = f". {decimals}f" if decimals is not None else "f"
    return format(percent, format_spec).strip() + "%"


# ---------------------------------------------------------------------------
# HIGH-LEVEL (multi-hop) HELPER – NOT REQUIRED, BUT AVAILABLE
# ---------------------------------------------------------------------------

def get_percentage_of_category(report_date: str, category: str, total_category: str = "total marketable securities", decimals: int = 1) -> str:
    """A convenience wrapper that internally chains two data-access calls followed by a computation.

    Agents *could* use this single function, but they are also free to call the
    lower-level tools (`get_amount_for_category` and `calculate_percentage`)
    themselves.  Providing both paths encourages exploration during evaluation.
    """
    part = get_amount_for_category(report_date, category)
    whole = get_amount_for_category(report_date, total_category)
    return calculate_percentage(part, whole, decimals)