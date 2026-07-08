import os
import sqlite3
from typing import List, Union, Tuple

"""
Augmented Tool Set
------------------
These helper functions form the public API that an autonomous agent can use to
navigate the augmented synthetic database produced by
`synthetic_db_generator_augmented.py`.

The main idea is that the agent now has to perform *multiple* hops:
    1. Resolve a free-form region name (or alias) ➜ canonical *region_id*.
    2. Use the numeric *region_id* to retrieve acreage information for a year.
    3. Obtain company-wide totals for that year.
    4. Convert the figures into a percentage.

Several additional utilities are provided that are **not** required for the
optimal plan; they act as distractors that could lead a non-careful agent down
longer reasoning paths.
"""

DB_PATH = os.getenv("SYNTHETIC_DB", "synthetic_finance.db")

###################################
# Internal (non-exported) helpers #
###################################

def _open_conn():
    """Return a fresh sqlite3 connection to the synthetic DB."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple) -> Union[Tuple, None]:
    with _open_conn() as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with _open_conn() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

############################
# Public tools for agents #
############################

def resolve_region_alias(name: str) -> int:
    """Return the *region_id* that corresponds to an arbitrary region *name*.

    The lookup is case-insensitive and searches both canonical names and every
    registered alias.  Raises a ValueError if the name cannot be resolved.

    Example:
        region_id = resolve_region_alias("USA")
    """
    result = _fetch_one(
        """
        SELECT region_id
        FROM region_aliases
        WHERE lower(alias) = lower(?)
        """,
        (name.strip(),),
    )
    if result is None:
        raise ValueError(f"Region name or alias '{name}' is not recognised.")
    return int(result[0])


def get_region_acres(region_identifier: Union[int, str], year: int) -> int:
    """Return net undeveloped acres (in thousands) for *region_identifier*.

    *region_identifier* may be either:
        • an integer *region_id*  (fast-path)
        • a string alias / name   (will be resolved via `resolve_region_alias`)

    Raises ValueError if no data exists for that (region, year) pair.
    """
    # Resolve to numeric id if needed
    if isinstance(region_identifier, str):
        region_id = resolve_region_alias(region_identifier)
    else:
        region_id = region_identifier

    result = _fetch_one(
        """
        SELECT acres_thousands
        FROM undeveloped_acres
        WHERE region_id = ? AND year = ?
        """,
        (region_id, year),
    )
    if result is None:
        raise ValueError(
            f"No acreage information found for region_id={region_id} in {year}."
        )
    return int(result[0])


def get_total_company_acres(year: int) -> int:
    """Return the *total* company-wide undeveloped acres (in thousands).

    Internally this is simply the row whose canonical_name is 'total'.
    """
    total_id_res = _fetch_one(
        """SELECT region_id FROM regions WHERE canonical_name = 'total'""", ()
    )
    if total_id_res is None:
        raise RuntimeError("Database is missing the canonical 'total' region entry.")
    total_id = int(total_id_res[0])
    return get_region_acres(total_id, year)


# -----------------------------------------------------------
# Convenience utilities (mathematical) – pure Python, no DB.
# -----------------------------------------------------------

def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> str:
    """Return percentage that *part* represents of *whole* as string (e.g. '9.2%')."""
    if whole == 0:
        raise ValueError("Cannot compute percentage with denominator zero.")
    pct = round(part / whole * 100, decimals)
    return f"{pct:.{decimals}f}%"


# -----------------------------------------------------------
# --------------  Additional (distractor) tools -------------
# -----------------------------------------------------------

def list_all_region_aliases(region_name: str) -> List[str]:
    """Return every registered alias for *region_name*.

    Primarily included as a distractor: answering the main question does **not**
    require enumerating aliases.  However, a less strategic agent might waste
    calls exploring this information.
    """
    region_id_res = _fetch_one(
        "SELECT region_id FROM regions WHERE lower(canonical_name)=lower(?)",
        (region_name,),
    )
    if region_id_res is None:
        raise ValueError(f"Unknown canonical region name '{region_name}'.")
    region_id = int(region_id_res[0])
    rows = _fetch_all(
        "SELECT alias FROM region_aliases WHERE region_id = ? ORDER BY alias;",
        (region_id,),
    )
    return [r[0] for r in rows]


def get_average_acres(region: str, start_year: int, end_year: int) -> float:
    """Return average undeveloped acres for *region* over an interval.

    Another distractor:  computing averages is unnecessary for the specific
    percentage asked but could lure an over-eager agent.
    """
    region_id = resolve_region_alias(region)
    rows = _fetch_all(
        """
        SELECT acres_thousands
        FROM undeveloped_acres
        WHERE region_id = ? AND year BETWEEN ? AND ?
        """,
        (region_id, start_year, end_year),
    )
    if not rows:
        raise ValueError("No data points in requested interval.")
    values = [int(r[0]) for r in rows]
    return sum(values) / len(values)
