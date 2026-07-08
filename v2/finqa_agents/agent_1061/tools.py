import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def get_operating_income(year: int, segment: str = "transaction_processing_services") -> Optional[float]:
    """
    Retrieve the operating income (in dollars) for a given year and segment.

    Args:
        year (int): Fiscal year (e.g. 2006).
        segment (str, optional): Business segment name. Defaults to
            "transaction_processing_services".

    Returns:
        float | None: The operating income value if available, otherwise ``None``.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM segment_financials
        WHERE segment = ? AND metric = 'operating_income' AND year = ?;
        """,
        (segment, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def calculate_percentage_change(new_value: float, old_value: float, digits: int = 0) -> str:
    """
    Calculate the percentage change from ``old_value`` to ``new_value``.

    The result is rounded to the specified number of digits (default: 0) and the
    percentage sign is appended so that the tool directly returns a display
    ready answer (e.g. "145%").

    Args:
        new_value (float): The newer / more recent value (numerator).
        old_value (float): The older / baseline value (denominator).
        digits (int, optional): Number of decimal places to round to. Defaults
            to 0 (nearest whole percent).

    Returns:
        str: Percentage change formatted as a string with "%" suffix.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percentage change because old_value is zero.")
    pct = round((new_value - old_value) / old_value * 100, digits)
    # Ensure formatting like 145% or 145.23%
    if digits == 0:
        return f"{int(pct)}%"
    return f"{pct:.{digits}f}%"