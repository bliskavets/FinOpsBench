import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_weighted_average_useful_life(asset_name: str, db_path: Optional[str] = None) -> float:
    """
    Retrieve the weighted-average useful life (in years) for a given intangible
    asset class.

    Parameters
    ----------
    asset_name : str
        The exact name of the intangible asset category to look up, e.g.
        "purchased technology".
    db_path : str, optional
        Path to the SQLite database.  If omitted, defaults to the standard
        synthetic_finance.db generated alongside this environment.

    Returns
    -------
    float
        The useful-life length in years.

    Usage example (agent perspective)
    ---------------------------------
    useful_life = get_weighted_average_useful_life("purchased technology")
    """
    database = db_path or DB_PATH
    with sqlite3.connect(database) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT useful_life_years
            FROM intangible_asset_useful_life
            WHERE asset_name = ?
            LIMIT 1;
            """,
            (asset_name.lower(),),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset '{asset_name}' not found in database.")
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def compute_straight_line_amortization_percentage(useful_life_years: float) -> str:
    """
    Compute the average yearly amortisation expense expressed as a percentage of
    the asset's initial carrying amount, assuming straight-line amortisation.

    Parameters
    ----------
    useful_life_years : float
        The useful life of the asset in years (e.g. 6).

    Returns
    -------
    str
        Percentage formatted with one decimal place and trailing percent sign,
        e.g. "16.7%".

    Usage example (agent perspective)
    ---------------------------------
    pct = compute_straight_line_amortization_percentage(6)
    """
    if useful_life_years <= 0:
        raise ValueError("Useful life must be positive.")
    percentage = 100.0 / useful_life_years
    return f"{percentage:.1f}%"