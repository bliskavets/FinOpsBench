import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection():
    """Internal helper that returns a read-only SQLite connection to the finance DB."""
    # URI mode with immutable=1 opens the DB read-only and prevents accidental writes by the agent
    uri_path = f"file:{DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri_path, uri=True)


# ---------------------------------------------------------------------------
# Domain specific tools – only a subset is truly needed for the question, but
# each tool exposes an intuitive, human-readable interface that an LLM agent
# can understand and chain together.
# ---------------------------------------------------------------------------

def get_non_vested_shares(year: int, timing: str) -> float:
    """Return the number of non-vested performance award shares (in thousands)
    at a specific moment of the given fiscal *year*.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2013).
    timing : str
        Either "beginning" (for the value at the start of the fiscal year) or
        "end" (for the value at the end of the fiscal year).

    Returns
    -------
    float
        Shares expressed in thousands.  Positive numbers indicate outstanding
        shares, negative numbers indicate forfeitures.
    """

    if timing not in {"beginning", "end"}:
        raise ValueError("timing must be either 'beginning' or 'end'")

    action_map = {
        "beginning": "beginning_of_year",
        "end": "end_of_year",
    }

    query = (
        "SELECT shares_thousands FROM performance_awards "
        "WHERE fiscal_year = ? AND category = 'non-vested' AND action = ? LIMIT 1;"
    )

    with _get_connection() as conn:
        cur = conn.execute(query, (year, action_map[timing]))
        row = cur.fetchone()

    if row is None:
        raise RuntimeError(f"No data found for year={year}, timing={timing}")

    return float(row[0])


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    The result is expressed as a signed percentage (e.g. +12.5 means growth,
    -8.3 means decline).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing pct change")

    return (new_value - old_value) / abs(old_value) * 100.0


def format_as_percentage(pct: float, round_to: int = 0) -> str:
    """Pretty-print *pct* as a percentage string with an explicit sign.

    By default the value is rounded to an integer – matching typical annual-
    report presentation styles (e.g. -25%).
    """
    pct_rounded = round(pct, round_to)
    sign = "" if pct_rounded < 0 else "+" if pct_rounded > 0 else ""
    value = int(pct_rounded) if round_to == 0 else pct_rounded
    return f"{sign}{value}%"