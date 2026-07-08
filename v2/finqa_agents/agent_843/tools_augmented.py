import sqlite3
from typing import List, Dict

# ---------------------------------------------------------------------------
# CONSTANTS & INTERNAL HELPERS
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"

# "Decoy" categories that are present in the augmented DB but **must not** be
# treated as part of the regular credit-commitment universe when the user needs
# the classic figures that appear in the annual report.
_DECOY_SET = {
    "reverse repurchase agreements",
    "securities lending agreements",
}


def _fetch_one(query: str, params: tuple = ()):
    """Run *query* and return the first column of the first row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s – %s" % (query, params))
        return row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(query, params).fetchall()


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# ---------------------------------------------------------------------------

def list_all_categories(include_decoys: bool = True, include_total: bool = True) -> List[str]:
    """Return every commitment category that exists in the DB.

    Parameters
    ----------
    include_decoys : bool
        If *False* the result will NOT list the decoy categories that are not
        part of the traditional credit-commitment disclosure in the report.
    include_total : bool
        If *False* the synthetic "total" line that was injected for data
        consistency will be omitted as well.
    """
    rows = _fetch_all("SELECT name FROM commitment_categories ORDER BY name")
    names: List[str] = [r[0] for r in rows]

    if not include_decoys:
        names = [n for n in names if n not in _DECOY_SET]
    if not include_total:
        names = [n for n in names if n.lower() != "total"]
    return names


def list_decoy_categories() -> List[str]:
    """Quick helper that returns only the *decoy* category names."""
    return sorted(_DECOY_SET)


def get_amount(category: str, year: int, region: str = "combined") -> int:
    """Return the amount (in millions of USD) for the requested triple.

    Example
    -------
    >>> get_amount("credit card lines", 2017, region="combined")
    678300
    """
    sql = (
        """SELECT ca.amount
           FROM commitment_amounts AS ca
           JOIN commitment_categories AS cc ON cc.id = ca.category_id
           JOIN regions              AS r  ON r.id  = ca.region_id
           WHERE lower(cc.name) = lower(?)
             AND  ca.year        = ?
             AND lower(r.name)  = lower(?)"""
    )
    return int(_fetch_one(sql, (category, year, region)))


def list_regions() -> List[str]:
    """Return the short names of all regions present in the DB."""
    rows = _fetch_all("SELECT name FROM regions ORDER BY name")
    return [r[0] for r in rows]


def get_core_categories() -> List[str]:
    """Return the set of *core* (non-decoy) categories, excluding the total line."""
    return list_all_categories(include_decoys=False, include_total=False)


def get_total_core_commitments(year: int) -> int:
    """Return the *total* of all core commitment categories for *year* (in millions).

    This replicates the figure disclosed in Citi's annual report. Internally the
    sum is computed on-the-fly by adding up the combined-region amounts of every
    core category – therefore the misleading decoy rows have no influence.
    """
    core_cats = get_core_categories()

    placeholders = ",".join(["?"] * len(core_cats))
    sql = (
        f"""SELECT SUM(ca.amount)
             FROM commitment_amounts AS ca
             JOIN commitment_categories AS cc ON cc.id = ca.category_id
             JOIN regions              AS r  ON r.id  = ca.region_id
             WHERE r.name = 'combined'
               AND ca.year = ?
               AND cc.name IN ({placeholders})"""
    )
    params = (year, *core_cats)
    return int(_fetch_one(sql, params))


def calculate_percentage(part: int, whole: int, round_to_int: bool = True) -> str:
    """Same helper as in the base environment – kept here for convenience."""
    if whole == 0:
        raise ValueError("Cannot divide by zero.")
    pct = (part / whole) * 100
    return f"{round(pct)}%" if round_to_int else f"{pct:.2f}%"


def get_credit_card_lines(year: int, region: str = "combined") -> int:
    """Specialised convenience wrapper for the most popular category."""
    return get_amount("credit card lines", year, region)


def get_total_raw_from_db(year: int) -> int:
    """Return the *raw* synthetic total for *year* (includes decoys).

    WARNING: This figure is *higher* than the traditional disclosure because it
    also sums the decoy categories that were injected to mislead careless
    solvers.
    """
    return get_amount("total", year, region="combined")
