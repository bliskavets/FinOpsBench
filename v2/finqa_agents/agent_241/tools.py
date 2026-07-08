import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple = ()) -> Union[float, None]:
    """Internal helper to execute a SELECT that returns a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------- Public tools given to the agent ---------------- #

def get_region_gas_bcf(region_name: str) -> float:
    """Return the volume of natural-gas produced (in Bcf) for the specified region.
    Example region names: "u.s. onshore", "canada", "north america onshore".
    """
    value = _fetch_single_value(
        "SELECT gas_bcf FROM region_production WHERE lower(region)=lower(?)", (region_name,)
    )
    if value is None:
        raise ValueError(f"Region '{region_name}' not found in production records.")
    return float(value)


def get_total_north_america_gas() -> float:
    """Convenience tool that returns total North America on-shore natural-gas volume (Bcf)."""
    return get_region_gas_bcf("north america onshore")


def calculate_percentage(part: float, whole: float, decimals: int = 2) -> str:
    """Compute percentage = part / whole * 100 and format it with the given number of decimals.
    Returns a string such as "78.72%".
    """
    if whole == 0:
        raise ValueError("Whole value cannot be zero when calculating percentage.")
    pct = (part / whole) * 100
    format_spec = f"{{:.{decimals}f}}%"
    return format_spec.format(pct)


__all__ = [
    "get_region_gas_bcf",
    "get_total_north_america_gas",
    "calculate_percentage",
]