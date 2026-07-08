import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location where the db generator stores the file

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_energy_price(year: int, commodity: str) -> Optional[float]:
    """
    Retrieve the price for the requested commodity and year.

    Parameters
    ----------
    year : int
        Four-digit year (e.g., 2017).
    commodity : str
        Either "WTI_OIL" or "NATURAL_GAS" (case-insensitive).

    Returns
    -------
    float | None
        The price if it exists in the database, otherwise ``None``.
    """
    commodity = commodity.upper()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT price
        FROM energy_prices
        WHERE year = ? AND commodity = ?
        LIMIT 1
        """,
        (year, commodity),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def calculate_percentage(part: float, whole: float, decimals: int = 2) -> str:
    """
    Calculate `part` as a percentage of `whole`.

    The result is rounded to the specified number of decimal places and a
    trailing percent sign is appended so that agents receive a human-readable
    string (e.g., "5.89%").
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage.")
    pct = round(part / whole * 100, decimals)
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)
