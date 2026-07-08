import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # Default location that all helpers will use

#######################################################################
# Low-level helper (kept private – not part of the public tool set)
#######################################################################

def _get_connection():
    """Internal helper that opens a read-only connection to the local sqlite DB."""
    # uri mode = read-only prevents accidental writes by the agent
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

#######################################################################
# Public tools (to be exposed to an agent) – EACH FUNCTION IS A TOOL
#######################################################################

@lru_cache(maxsize=None)
def list_available_asset_classes(year: int):
    """
    Return a list of all asset classes that have a stored amount for the
    specified calendar year.
    This can help an agent discover which exact labels exist in the DB.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT asset_class
            FROM aus_assets
            WHERE year = ?
            ORDER BY asset_class;
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


@lru_cache(maxsize=None)
def get_asset_amount_for_year(asset_class: str, year: int):
    """
    Return the amount (in billions) for the given asset_class in the given year.
    If the pair is not present in the data, None is returned.
    """
    asset_class_lower = asset_class.lower().strip()
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount_billion
            FROM aus_assets
            WHERE lower(asset_class) = ? AND year = ?
            LIMIT 1;
            """,
            (asset_class_lower, year),
        )
        row = cur.fetchone()
    return row[0] if row else None


def calculate_percentage(part: float, whole: float, precision: int = 0):
    """
    Compute the percentage that *part* represents of *whole*.
    The result is returned as a string with a '%' sign appended.  By default
    the value is rounded to the nearest whole number, but the caller can
    request a different number of decimal places via *precision*.
    """
    if whole == 0:
        raise ValueError("'whole' value cannot be zero when computing percentage")
    percentage_value = (part / whole) * 100
    formatted = f"{percentage_value:.{precision}f}%" if precision > 0 else f"{round(percentage_value)}%"
    return formatted

#######################################################################
# Convenience wrapper (optional tool) – brings everything together
#######################################################################

def percentage_of_asset_in_long_term(asset_class: str, year: int, precision: int = 0):
    """
    Return what percentage of total long-term assets under supervision is
    comprised of *asset_class* for a given *year*.
    This is essentially a one-liner that internally calls the lower-level
    tools above.  Agents can choose to either call this directly or compose
    the underlying tools themselves.
    """
    numerator = get_asset_amount_for_year(asset_class, year)
    denominator = get_asset_amount_for_year("total long-term", year)
    if numerator is None or denominator is None:
        raise ValueError("Required data missing in database")
    return calculate_percentage(numerator, denominator, precision)
