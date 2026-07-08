import sqlite3
from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# Tools (Augmented Version)
# ---------------------------------------------------------------------------
# Every tool below is meant to be an *atomic* building-block that can be chained
# by an autonomous agent.  None of the functions, by themselves, yields the
# final answer to the stated question.  Instead, the agent needs several hops
# to navigate the database indirection and aggregate results.
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"

# ----------------------------- Internal Helpers -----------------------------

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SELECT query and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# ------------------------------- Public Tools -------------------------------

def list_fiscal_years() -> List[int]:
    """Return all fiscal years present in the database in ascending order."""
    rows = _fetch_all("SELECT year FROM fiscal_years ORDER BY year ASC")
    return [r[0] for r in rows]

def get_year_id(year: int) -> int:
    """Return the internal surrogate key for a given fiscal year.

    Raises
    ------
    ValueError
        If the year does not exist inside the *fiscal_years* table.
    """
    rows = _fetch_all("SELECT id FROM fiscal_years WHERE year = ?", (year,))
    if not rows:
        raise ValueError(f"Year {year} is not present in the database.")
    return rows[0][0]

def list_reserve_types() -> List[str]:
    """Return the textual names of all reserve types present in the DB."""
    rows = _fetch_all("SELECT type_name FROM reserve_types ORDER BY type_name")
    return [r[0] for r in rows]

def get_reserve_type_id(type_name: str) -> int:
    """Return the internal ID for a given *reserve type* name."""
    rows = _fetch_all(
        "SELECT id FROM reserve_types WHERE type_name = ?", (type_name,)
    )
    if not rows:
        raise ValueError(f"Unknown reserve type: {type_name!r}")
    return rows[0][0]

def get_reserve_amount_components(year_id: int, reserve_type_id: int) -> List[Tuple[str, int]]:
    """Return the individual (component, amount_millions) tuples for a
    particular *year* / *reserve_type*.

    The amounts are expressed in *millions of dollars* exactly as stored.
    """
    rows = _fetch_all(
        """
        SELECT component, amount_millions
          FROM reserve_amounts
         WHERE year_id = ? AND reserve_type_id = ?
        """,
        (year_id, reserve_type_id),
    )
    # Could return an empty list if the given combination has no data – leave
    # it to the caller to decide whether that's an error condition.
    return [(comp, amt) for comp, amt in rows]

def sum_amounts(amounts: List[int]) -> int:
    """Return the arithmetic SUM of a list of integers."""
    return sum(amounts)

# ------------------------- A Couple of Distractor Tools ------------------------

def get_letters_of_credit_total(year: int) -> int:
    """Return the *letters_of_credit* reserve for a given year (if any).

    This tool is *not* needed to answer the target question but may appear
    tempting to an agent that does not carefully read the prompt.
    """
    yid = get_year_id(year)
    rid = get_reserve_type_id("letters_of_credit")
    components = get_reserve_amount_components(yid, rid)
    return sum_amounts([amt for _c, amt in components])

def get_all_reserve_components_for_year(year: int) -> Dict[str, List[Tuple[str, int]]]:
    """Return a mapping from *reserve_type* -> list[(component, amount_millions)].

    This broad, information-dense tool will usually provide far more data than
    what is strictly necessary; it exists mainly to increase the search space.
    """
    yid = get_year_id(year)
    rows = _fetch_all(
        """
        SELECT rt.type_name, ra.component, ra.amount_millions
          FROM reserve_amounts ra
          JOIN reserve_types rt ON rt.id = ra.reserve_type_id
         WHERE ra.year_id = ?
        """,
        (yid,),
    )
    result: Dict[str, List[Tuple[str, int]]] = {}
    for rtype, component, amt in rows:
        result.setdefault(rtype, []).append((component, amt))
    return result