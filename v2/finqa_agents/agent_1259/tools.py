import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # default location; the tests will generate it here

# -------------  INTERNAL DB ACCESS HELPERS -------------

def _get_connection():
    """Return a new SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


# -------------  PUBLIC TOOLS -------------

def fetch_contractual_obligation_amount(obligation_type: str, year: int) -> float:
    """
    Retrieve the monetary amount (in millions of USD) for a specific contractual
    obligation type in a given year.

    Parameters
    ----------
    obligation_type : str
        The name of the obligation (e.g., "long-term debt obligations", "total").
        The matching is case-insensitive and ignores parentheses / footnote
        markers that sometimes appear in the raw disclosure.
    year : int
        Four-digit year to look up.

    Returns
    -------
    float
        Amount expressed in millions of USD.
    """
    norm_name = obligation_type.lower().strip()
    if norm_name.endswith("(1)") or norm_name.endswith("(2)"):
        # very simple cleanup for footnote numbers
        norm_name = norm_name.split("(")[0].strip()

    query = (
        """
        SELECT amount
        FROM contractual_obligations
        WHERE LOWER(obligation_type) = ?
          AND year = ?
        """
    )
    with _get_connection() as con:
        cur = con.execute(query, (norm_name, year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data found for obligation_type='{obligation_type}', year={year}"
            )
        return float(row[0])


def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """
    Utility tool that calculates the percentage of `part` relative to `whole`.

    The result is rounded to a specified number of decimal places and returned
    as a string with a percent sign (e.g., "67.8%").

    Parameters
    ----------
    part : float
        Numerator value.
    whole : float
        Denominator value.
    decimals : int, default 1
        Number of decimal places to round to.

    Returns
    -------
    str
        Percentage formatted with a trailing percent sign.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage: 'whole' is zero.")
    pct = round(part / whole * 100, decimals)
    # Using f-string to ensure we always get the correct number of decimals even
    # when decimals == 0 (e.g., 68.0 -> 68.0%)
    format_spec = f".{{decimals}}f" if decimals > 0 else ""
    formatted = (f"{pct:.{decimals}f}" if decimals > 0 else f"{int(pct)}") + "%"
    return formatted
