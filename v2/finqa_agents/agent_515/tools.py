import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

############################
# Basic helper (internal)  #
############################

def _fetch_exposure(rating_category: str, year: int):
    """Internal helper to get the exposure value from the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT exposure
        FROM rating_exposures
        WHERE rating_category = ? AND year = ?
        """,
        (rating_category.lower(), year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No exposure found for rating '{rating_category}' and year {year}.")
    return float(row[0])

######################################
# Public tools available to the agent #
######################################

def exposure_for_rating_2014(rating_category: str) -> float:
    """
    Retrieve the 2014 exposure (net of all collateral, in millions) for a given rating category
    from the firm’s derivative receivables. The function returns the exposure as a float.
    Example usage:
        >>> exposure_for_rating_2014("aaa/aaa to aa-/aa3")
        19202.0
    """
    return _fetch_exposure(rating_category.lower(), 2014)

def exposure_for_rating_2013(rating_category: str) -> float:
    """
    Retrieve the 2013 exposure (net of all collateral, in millions) for a given rating category.
    Not required for the target question, but provided to make the environment a bit richer.
    """
    return _fetch_exposure(rating_category.lower(), 2013)


def list_available_rating_categories() -> list:
    """
    Return a list of all rating categories present in the database. Useful for exploration.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT rating_category FROM rating_exposures;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]