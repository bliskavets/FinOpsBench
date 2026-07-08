import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _query_useful_life(segment: str, category: str) -> Optional[int]:
    """Internal helper that fetches the useful life (in years) for the given
    segment & asset category from the local SQLite database.

    Parameters
    ----------
    segment : str
        Name of the reporting segment (case-insensitive match).
    category : str
        Either "software" or "other_intangible_assets".

    Returns
    -------
    Optional[int]
        The weighted-average useful life in years. Returns None if the pair is
        not found in the database.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT useful_life_years
        FROM useful_lives
        WHERE LOWER(segment_name) = LOWER(?)
          AND LOWER(asset_category) = LOWER(?);
        """,
        (segment, category),
    )
    row = cur.fetchone()
    conn.close()
    if row:
        return row[0]
    return None


# ----------------------- Public tools for the agent ------------------------

def get_software_useful_life(segment_name: str) -> int:
    """Return the weighted-average useful life (in years) of SOFTWARE for the
    specified reporting segment.

    Example usage::
        years = get_software_useful_life("Primary Metals")
    """
    result = _query_useful_life(segment_name, "software")
    if result is None:
        raise ValueError(f"Software useful life for segment '{segment_name}' not found.")
    return result


def get_other_intangible_useful_life(segment_name: str) -> int:
    """Return the weighted-average useful life (in years) of OTHER INTANGIBLE
    ASSETS for the specified reporting segment.

    Example usage::
        years = get_other_intangible_useful_life("Primary Metals")
    """
    result = _query_useful_life(segment_name, "other_intangible_assets")
    if result is None:
        raise ValueError(
            f"Other intangible assets useful life for segment '{segment_name}' not found."
        )
    return result


__all__ = [
    "get_software_useful_life",
    "get_other_intangible_useful_life",
]