import sqlite3
from typing import Union

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _query_single_value(sql: str, params: tuple) -> Union[int, None]:
    """Helper: execute a query expected to return a single numeric cell."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Primary tools that an agent can leverage
# ---------------------------------------------------------------------------

def fetch_segment_net_sales_mn(segment_name: str, fiscal_year: int) -> int:
    """
    Retrieve net sales (in millions of USD) for a particular reporting segment
    and fiscal year.

    Args:
        segment_name: Name of the reporting segment (case-insensitive).
        fiscal_year:  The fiscal year to retrieve (e.g., 2005).

    Returns:
        Net sales figure as an integer (millions of USD).
    """
    sql = (
        "SELECT net_sales_mn FROM segment_sales "
        "WHERE LOWER(segment_name)=LOWER(?) AND fiscal_year=? LIMIT 1;"
    )
    value = _query_single_value(sql, (segment_name, fiscal_year))
    if value is None:
        raise ValueError(
            f"No net sales found for segment '{segment_name}' in fiscal year {fiscal_year}."
        )
    return value


def fetch_total_sales_mn(fiscal_year: int) -> int:
    """
    Retrieve the company-wide total net sales (in millions of USD) for a given
    fiscal year.

    Args:
        fiscal_year: The fiscal year to query.

    Returns:
        Total net sales as an integer (millions of USD).
    """
    sql = (
        "SELECT net_sales_mn FROM segment_sales "
        "WHERE LOWER(segment_name)='total' AND fiscal_year=? LIMIT 1;"
    )
    value = _query_single_value(sql, (fiscal_year,))
    if value is None:
        raise ValueError(f"No total net sales found for fiscal year {fiscal_year}.")
    return value


def calculate_percentage(part: int, whole: int, round_to: int = 0) -> str:
    """
    Compute the percentage share of `part` relative to `whole`.

    Args:
        part:      Numerator value.
        whole:     Denominator value (must be non-zero).
        round_to:  Number of decimal places to round to (default = 0 for an
                    integer-like percentage).

    Returns:
        Percentage formatted as a string with a trailing percent sign, e.g.
        "26%" or "26.3%" depending on rounding.
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero for percentage computation.")
    percentage = round((part / whole) * 100, round_to)
    # If round_to is 0, avoid displaying trailing .0
    if round_to == 0:
        percentage = int(percentage)
    return f"{percentage}%"