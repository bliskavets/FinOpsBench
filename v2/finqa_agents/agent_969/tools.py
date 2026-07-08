import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to create a read-only SQLite connection."""
    path = db_path or DB_PATH
    # Using uri mode to open as read-only (defensive, DB is local)
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ----------------------------------------
#               Public Tools
# ----------------------------------------

def get_proved_undeveloped_reserves(region: str, year: int) -> float:
    """
    Return the proved undeveloped reserves volume (in MMboe) for the specified
    region and year.

    Parameters
    ----------
    region: str
        Name of the geographic region (e.g. "US Onshore", "Canada",
        "North America").
    year: int
        Calendar year of interest, expressed as four-digit integer (e.g. 2010).

    Returns
    -------
    float
        The proved undeveloped reserves volume measured in MMboe.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT volume_mmboe
            FROM proved_undeveloped_reserves
            WHERE lower(region) = lower(?) AND year = ?
            """,
            (region, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No proved undeveloped reserves data for region={region!r}, year={year}")
        return float(row[0])


def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """
    Calculate `part` as a percentage of `whole` and return a formatted string
    like "49.5%".

    This tool intentionally separates the arithmetic from the data-retrieval
    tool so that an agent needs to combine information from multiple calls.
    """
    if whole == 0:
        raise ZeroDivisionError("`whole` value cannot be zero when calculating percentage")
    pct = (part / whole) * 100
    formatted = f"{pct:.{decimals}f}%"
    return formatted
