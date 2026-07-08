import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default location used by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools – agents cannot call underscored names)
# ---------------------------------------------------------------------------

def _get_connection(path: str = DB_PATH) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic DB."""
    # `check_same_thread=False` allows potential concurrent access by the agent.
    return sqlite3.connect(path, check_same_thread=False)

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_fleet_business_lines() -> List[str]:
    """Return a list of all line-of-business names that have fleet statistics.

    Example:
        ["residential", "small-container commercial", "large-container industrial", "total"]
    """
    conn = _get_connection()
    try:
        cursor = conn.execute("SELECT line_of_business FROM fleet_stats ORDER BY id;")
        return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


def vehicle_count_for_business(line_of_business: str) -> int:
    """Return the number of vehicles for the specified line of business.

    Args:
        line_of_business: The exact name of the business line, e.g. "residential".

    Returns:
        The integer vehicle count.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            "SELECT num_vehicles FROM fleet_stats WHERE line_of_business = ?;",
            (line_of_business,),
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"Unknown line of business: {line_of_business!r}")
        return int(row[0])
    finally:
        conn.close()


def compute_ratio(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute the ratio numerator / denominator and format it.

    The result is rounded to the requested number of decimal places and
    converted to a string. Trailing ".0" is stripped for readability.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; ratio is undefined.")

    ratio = numerator / denominator
    formatted = f"{ratio:.{decimals}f}"
    if formatted.endswith(".0"):
        formatted = formatted[:-2]
    return formatted
