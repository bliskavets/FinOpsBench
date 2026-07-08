import sqlite3
from pathlib import Path

# Default location of the database that synthetic_db_generator.py creates
DEFAULT_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# --------------------------------------------------------------------------------------
# Database-access helper (kept private – not exposed as a tool, only used internally)
# --------------------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Internal helper that executes a SELECT ... LIMIT 1 query and returns the first
    column of the first row. Raises ValueError if nothing is found.
    """
    db_path = DEFAULT_DB_PATH
    if not db_path.exists():
        raise FileNotFoundError(
            "Synthetic finance database not found. Ensure synthetic_db_generator.py has been run "
            f"and created {db_path} before using the tools."
        )

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the database.")
        return row[0]


# --------------------------------------------------------------------------------------
# Exposed tools
# --------------------------------------------------------------------------------------

def get_intangible_asset_useful_life(asset_name: str) -> float:
    """Return the weighted-average useful life (in years) for a given intangible asset.

    Parameters
    ----------
    asset_name : str
        The category name of the intangible asset (e.g., "trademarks", "purchased technology", etc.)

    Returns
    -------
    float
        Useful life in years for the specified asset.
    """
    query = """
        SELECT useful_life_years
        FROM intangible_assets
        WHERE lower(asset_name) = lower(?)
        LIMIT 1;
    """
    return float(_fetch_one(query, (asset_name,)))


def compute_yearly_amortization_rate(useful_life_years: float) -> float:
    """Compute the straight-line yearly amortization rate given an asset's useful life.

    The formula used is: rate = 1 / useful_life_years.  The function returns the
    rate as a decimal fraction (e.g., 0.125 for 12.5%).
    """
    if useful_life_years <= 0:
        raise ValueError("Useful life must be positive.")
    return 1.0 / useful_life_years


def format_rate_as_percentage(rate: float, decimals: int = 1) -> str:
    """Convert a decimal amortization rate into a percentage string.

    Examples
    --------
    >>> format_rate_as_percentage(0.125)
    '12.5%'
    """
    percentage_value = rate * 100.0
    # Format with the requested decimal precision but remove trailing zeros / dot.
    formatted = f"{percentage_value:.{decimals}f}".rstrip("0").rstrip(".")
    return f"{formatted}%"