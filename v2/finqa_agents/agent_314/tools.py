import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Low-level helper (NOT a tool – intentionally kept private)
# ---------------------------------------------------------------------------

def _fetch_single_value(column: str, year: int, asset_type: str) -> Optional[float]:
    """Internal helper that pulls a *single* numeric column for a given
    (year, asset_type) combination from the *aum_components* table. Returns
    the value as a float or *None* if no row exists.  The helper keeps the
    public tools concise and enforces parameter validation in exactly one
    place.
    """
    allowed_cols = {
        "starting_aum",
        "net_inflows",
        "market_change",
        "fx_impact",
        "ending_aum",
    }
    if column not in allowed_cols:
        raise ValueError(f"Unsupported column '{column}'. Allowed: {sorted(allowed_cols)}")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT {col}
          FROM aum_components
         WHERE year = ? AND asset_type = ?
        """.format(col=column),
        (year, asset_type),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def get_fx_impact_for_asset(year: int, asset_type: str = "multi_asset") -> float:
    """Return the FX-impact (in millions) on AUM for *asset_type* in *year*."""
    return _fetch_single_value("fx_impact", year, asset_type)

def get_ending_aum_for_asset(year: int, asset_type: str = "multi_asset") -> float:
    """Return the year-end AUM (in millions) for *asset_type* in *year*."""
    return _fetch_single_value("ending_aum", year, asset_type)

def calculate_percentage(numerator: float, denominator: float) -> float:
    """Return *numerator* expressed as a percentage of *denominator* (e.g.,-3.4)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero in percentage calculation.")
    return (numerator / denominator) * 100.0

def format_percentage(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with *decimals* decimal places, keeping the sign.
    Example: ‑3.37 -> "-3.4%".
    """
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)