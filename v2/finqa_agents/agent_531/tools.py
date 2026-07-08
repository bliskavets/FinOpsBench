import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # All tools will use the same SQLite file.

# -----------------------------------------------------------------------------
# Tools that might be useful for the agent
# -----------------------------------------------------------------------------

def get_useful_life_years(asset_name: str) -> int:
    """
    Retrieve the weighted-average useful life (in years) for a given intangible
    asset category.

    Parameters
    ----------
    asset_name : str
        The exact name of the intangible asset as stored in the database, e.g.
        "purchased technology".

    Returns
    -------
    int
        The useful life in full years. Raises KeyError if the asset is not
        present in the database.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT useful_life_years
        FROM intangible_useful_lives
        WHERE lower(asset_name) = lower(?)
        """,
        (asset_name,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise KeyError(f"Asset '{asset_name}' not found in useful-life table.")
    return int(row[0])


def calculate_straight_line_amortization_rate(useful_life_years: int) -> float:
    """
    Compute the annual straight-line amortization rate given an asset's useful
    life. The rate is expressed as a percentage of the gross carrying amount
    that will be expensed each year.

    For example, a six-year useful life corresponds to 1/6 = 16.7% per year.

    Parameters
    ----------
    useful_life_years : int
        The asset's useful life in years.

    Returns
    -------
    float
        Annual amortization rate as a percentage (not formatted), rounded to
        one decimal place.
    """
    if useful_life_years <= 0:
        raise ValueError("Useful life must be positive.")
    rate = 100 / useful_life_years
    # round to a single decimal to match reporting convention
    return round(rate, 1)


# -----------------------------------------------------------------------------
# Additional utilities (potential distractions for the agent)
# -----------------------------------------------------------------------------

def list_all_intangible_assets() -> List[str]:
    """Return a list of all distinct intangible asset categories present."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT asset_name FROM intangible_useful_lives")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_assets_with_useful_life_longer_than(n_years: int) -> List[Tuple[str, int]]:
    """Return assets whose useful life exceeds the specified threshold."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """SELECT asset_name, useful_life_years
               FROM intangible_useful_lives
              WHERE useful_life_years > ?""",
        (n_years,),
    )
    rows = cur.fetchall()
    conn.close()
    return [(r[0], r[1]) for r in rows]
