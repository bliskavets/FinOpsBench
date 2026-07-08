import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_exposure_for_rating_bucket(year: int, rating_bucket: str) -> int:
    """
    Return the exposure (net of all collateral) for the specified rating bucket
    and year.

    Parameters
    ----------
    year : int
        The calendar year (e.g., 2014).
    rating_bucket : str
        The rating bucket in exactly the wording used in the firm report,
        e.g. "a+/a1 to a-/a3" (case-insensitive).

    Returns
    -------
    int
        Exposure amount in USD millions.
    """
    rating_bucket_norm = rating_bucket.lower().strip()

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT exposure_net_usd
              FROM exposures
             WHERE year = ?
               AND LOWER(rating_bucket) = ?
            """,
            (year, rating_bucket_norm,),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No exposure found for rating bucket '{rating_bucket}' in year {year}."
        )

    return row[0]


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_total_exposure_for_year(year: int) -> int:
    """
    Return the *total* exposure (net of all collateral) across all rating
    buckets for the given year.

    Parameters
    ----------
    year : int
        The calendar year (e.g., 2014).

    Returns
    -------
    int
        Total exposure amount in USD millions.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT exposure_net_usd
              FROM exposures
             WHERE year = ?
               AND LOWER(rating_bucket) = 'total'
            """,
            (year,),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"Total exposure not found for year {year}.")

    return row[0]


# ---------------------------------------------------------------------------
# (Optional) TOOL 3 – a helper that may be useful but is NOT strictly required
# to answer the current question.  Including it here makes the environment less
# trivial and gives agents another path to retrieve relevant information.
# ---------------------------------------------------------------------------

def list_available_rating_buckets(year: int) -> List[str]:
    """
    List all rating buckets that have exposure data for a given year.  The
    returned list excludes the special "total" bucket.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT rating_bucket
              FROM exposures
             WHERE year = ?
               AND LOWER(rating_bucket) <> 'total'
            """,
            (year,),
        )
        buckets = [row[0] for row in cur.fetchall()]
    return buckets
