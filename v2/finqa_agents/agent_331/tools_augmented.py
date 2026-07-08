import sqlite3
from typing import List, Tuple

"""
Tools for the *augmented* synthetic finance environment (step-6)
----------------------------------------------------------------
All functions below are thin wrappers around the SQLite database that was
created by `synthetic_db_generator_augmented.py`.

The design purposefully breaks the retrieval of a single figure into several
smaller hops so that an agent has to chain multiple tools together to obtain
a useful piece of information.

Key tables in the DB (see generator for details):
    - rating_buckets(id, name, broad_class, quality_rank)
    - calendar_years(id, year)
    - exposures(id, rating_bucket_id, calendar_year_id, exposure_net_usd)
    - yearly_totals(id, calendar_year_id, total_exposure_usd)
    - commentary(id, note)                      # <- irrelevant noise

`DB_PATH` is configurable but defaults to the location used by the DB
generator.
"""

DB_PATH = "synthetic_finance.db"  # default path – can be overridden by importers

# ---------------------------------------------------------------------------
# BASIC LOOK-UP TOOLS (intentionally granular)
# ---------------------------------------------------------------------------

def get_rating_bucket_id(bucket_name: str) -> int:
    """Return the *internal* ID for a given rating bucket name (case-insensitive).

    Parameters
    ----------
    bucket_name : str
        The rating bucket exactly as used in the firm report,
        e.g. "a+/a1 to a-/a3".

    Returns
    -------
    int
        The primary-key ID from `rating_buckets` table.
    """
    name_norm = bucket_name.lower().strip()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM rating_buckets WHERE name = ?;",
            (name_norm,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Rating bucket '{bucket_name}' not found in database.")
    return row[0]


def get_calendar_year_id(year_int: int) -> int:
    """Return the *internal* ID for a calendar year (e.g. 2014 → 3)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM calendar_years WHERE year = ?;",
            (year_int,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year_int} not present in database.")
    return row[0]


# ---------------------------------------------------------------------------
# CORE NUMERIC RETRIEVAL TOOLS
# ---------------------------------------------------------------------------

def get_exposure_net_usd(rating_bucket_id: int, calendar_year_id: int) -> int:
    """Return the exposure (net of collateral) in USD millions.

    Both arguments are *IDs* obtained via other tools.  Splitting look-ups this
    way forces agents to perform more than one hop.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT exposure_net_usd
              FROM exposures
             WHERE rating_bucket_id = ?
               AND calendar_year_id = ?;
            """,
            (rating_bucket_id, calendar_year_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("No exposure entry for the provided bucket/year IDs.")
    return row[0]


def get_year_total_exposure_usd(calendar_year_id: int) -> int:
    """Return the *total* exposure (net of collateral) for a given year ID.

    The figure comes from the `yearly_totals` table, *not* from the exposures
    table.  Agents could, in principle, reconstruct the total by summing bucket
    rows, but this shortcut exists as a dedicated tool.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_exposure_usd FROM yearly_totals WHERE calendar_year_id = ?;",
            (calendar_year_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Total exposure for the given year ID not found.")
    return row[0]

# ---------------------------------------------------------------------------
# DISCOVERY / NOISE TOOLS – MAY OR MAY NOT BE USEFUL
# ---------------------------------------------------------------------------

def list_rating_buckets_by_class(broad_class: str) -> List[str]:
    """Return all rating bucket names belonging to the specified broad class.

    Examples of *broad_class* are "investment grade", "speculative", "default".
    The function is *not* required to answer the target question but can act as
    a discovery helper for agents.
    """
    class_norm = broad_class.lower().strip()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM rating_buckets WHERE LOWER(broad_class) = ? ORDER BY quality_rank;",
            (class_norm,),
        )
        names = [row[0] for row in cur.fetchall()]
    return names


def list_commentary_notes(limit: int = 5) -> List[str]:
    """Return *irrelevant* commentary notes stored in the DB.

    Pure distractor tool – included to make the environment slightly noisier.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT note FROM commentary LIMIT ?;", (limit,))
        notes = [row[0] for row in cur.fetchall()]
    return notes


# ---------------------------------------------------------------------------
# Convenience helper (1-hop) – could be used as an *alternative* route.
# ---------------------------------------------------------------------------

def get_exposure_by_bucket_name(year: int, bucket_name: str) -> int:
    """Directly fetch exposure for *year & bucket name* in one hop.

    This helper provides a shorter route but internally composes the smaller
    tools defined above.  Including it makes the toolset richer while still
    adhering to the DB abstraction barrier.
    """
    rb_id = get_rating_bucket_id(bucket_name)
    cy_id = get_calendar_year_id(year)
    return get_exposure_net_usd(rb_id, cy_id)
