import sqlite3
from typing import Optional

# Tools operate over the synthetic_finance.db file that is produced by
# synthetic_db_generator.py.  For simplicity we assume the database already
# exists in the current working directory when the tools are invoked.  In a
# more general setup the DB path could be made configurable via an environment
# variable.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – internal use only
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Utility helper to fetch a single integer cell from the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_intangible_asset_amount(asset_name: str) -> int:
    """
    Return the fair value (in thousands of dollars) assigned to a specific
    identifiable intangible asset recognised in the Marketo acquisition.

    Arguments
    ---------
    asset_name : str
        Exact name of the asset (case-insensitive match).

    Returns
    -------
    int
        Fair value expressed in *thousands* of U.S. dollars.
    """
    query = (
        "SELECT amount_in_thousands FROM intangible_assets "
        "WHERE LOWER(asset_name) = LOWER(?)"
    )
    result = _fetch_single_value(query, (asset_name,))
    if result is None:
        raise ValueError(f"Asset '{asset_name}' not found in database.")
    return result


def get_intangible_asset_useful_life(asset_name: str) -> int:
    """
    Return the weighted-average useful life (in years) assigned to a specific
    identifiable intangible asset recognised in the Marketo acquisition.

    Arguments
    ---------
    asset_name : str
        Exact name of the asset (case-insensitive match).

    Returns
    -------
    int
        Useful life in years.
    """
    query = (
        "SELECT useful_life_years FROM intangible_assets "
        "WHERE LOWER(asset_name) = LOWER(?)"
    )
    result = _fetch_single_value(query, (asset_name,))
    if result is None:
        raise ValueError(f"Asset '{asset_name}' not found in database.")
    if result is None:
        raise ValueError(f"Useful life for asset '{asset_name}' is not available.")
    return result


def calculate_straight_line_amortisation(amount_in_thousands: int, useful_life_years: int) -> int:
    """
    Compute the yearly amortisation expense (in thousands of dollars) for an
    intangible asset using straight-line amortisation.

    The function intentionally keeps numbers in *thousands* to match the
    original filing and avoid floating-point issues.  The caller can multiply
    by 1,000 later if figures in absolute dollars are required.
    """
    if useful_life_years == 0:
        raise ZeroDivisionError("Useful life cannot be zero.")
    return amount_in_thousands // useful_life_years
