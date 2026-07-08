import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

########################################
# Helper that opens a read-only connection
########################################

def _get_conn():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # uri mode = ro so that tools cannot accidentally mutate the DB
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

########################################
# Public tool functions
########################################

def list_available_intangible_assets() -> List[str]:
    """Return a list with the names of all intangible assets stored in the database."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT asset_name FROM intangible_assets ORDER BY asset_name;")
        return [row[0] for row in cur.fetchall()]


def fetch_asset_fair_value_thousands(asset_name: str) -> float:
    """Return the preliminary fair value (in thousands of USD) for the given intangible asset.

    Parameters
    ----------
    asset_name : str
        The name of the intangible asset (case insensitive).
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fair_value_thousands
            FROM intangible_assets
            WHERE LOWER(asset_name) = LOWER(?)
            """,
            (asset_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset '{asset_name}' not found in intangible_assets table.")
        return float(row[0])


def fetch_useful_life_years(asset_name: str) -> float:
    """Return the estimated useful life (in years) for the given intangible asset.

    Parameters
    ----------
    asset_name : str
        The name of the intangible asset (case insensitive).
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT useful_life_years
            FROM amortization_periods
            WHERE LOWER(asset_name) = LOWER(?)
            """,
            (asset_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Asset '{asset_name}' not found in amortization_periods table.")
        return float(row[0])


def get_straight_line_amortization_expense(asset_name: str) -> float:
    """Compute the straight-line yearly amortization expense for the specified intangible asset (in thousands USD).

    The value is calculated as:
        fair_value_thousands / useful_life_years
    """
    value = fetch_asset_fair_value_thousands(asset_name)
    years = fetch_useful_life_years(asset_name)
    return value / years
