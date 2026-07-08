import sqlite3
from typing import List, Tuple, Optional

"""
A richer, higher-level toolkit built on top of the *augmented* synthetic
finance database (synthetic_finance.db).

The toolbox intentionally exposes only business-level, read-only helpers; it
never allows callers to issue raw SQL.  An autonomous agent has to compose a
few of these helpers to obtain the final answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[int]:
    """Run *query* expecting a single numeric cell; return None if absent."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Return a list of rows for *query* (no post-processing)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
#                       EXPOSED   TOOL   FUNCTIONS
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """Return the list of all company names present in the DB."""
    rows = _fetch_all("SELECT name FROM companies ORDER BY name;", ())
    return [r[0] for r in rows]


def get_company_id(company_name: str) -> Optional[int]:
    """Internal lookup helper mainly useful as a first hop for other tools."""
    return _fetch_one("SELECT id FROM companies WHERE name = ?;", (company_name,))


def get_years_with_revenue(company_name: str) -> List[int]:
    """Return every *year* for which *company_name* has base revenue entries."""
    rows = _fetch_all(
        """
        SELECT DISTINCT year
        FROM base_revenue br
        JOIN companies c ON c.id = br.company_id
        WHERE c.name = ?
        ORDER BY year;
        """,
        (company_name,),
    )
    return [r[0] for r in rows]


def get_base_revenue(company_name: str, year: int) -> Optional[int]:
    """Return the *base* (gross) revenue, in millions USD, for the given pair.

    Example
    -------
    >>> get_base_revenue("Entergy Wholesale Commodities", 2015)
    2800
    """
    return _fetch_one(
        """
        SELECT br.amount
        FROM base_revenue br
        JOIN companies c ON c.id = br.company_id
        WHERE c.name = ? AND br.year = ?;
        """,
        (company_name, year),
    )


def list_revenue_adjustments(company_name: str, year: int) -> List[Tuple[str, int]]:
    """Return *all* adjustment lines (description, amount) for the pair.

    Signed amounts indicate whether the adjustment is positive or negative.
    """
    rows = _fetch_all(
        """
        SELECT ra.description, ra.amount
        FROM revenue_adjustments ra
        JOIN companies c ON c.id = ra.company_id
        WHERE c.name = ? AND ra.year = ?
        ORDER BY ra.id;
        """,
        (company_name, year),
    )
    return [(desc, amt) for desc, amt in rows]


def get_total_revenue_adjustments(company_name: str, year: int) -> Optional[int]:
    """Return the *sum* of all revenue adjustments for (company, year)."""
    return _fetch_one(
        """
        SELECT SUM(ra.amount)
        FROM revenue_adjustments ra
        JOIN companies c ON c.id = ra.company_id
        WHERE c.name = ? AND ra.year = ?;
        """,
        (company_name, year),
    )


def get_net_revenue(company_name: str, year: int) -> Optional[int]:
    """Convenience helper that computes :  base + Σ(adjustments).

    Even though this aggregates everything in one hop, an agent may still
    decide to call the lower-level primitives to double-check numbers.
    """
    base = get_base_revenue(company_name, year)
    if base is None:
        return None
    total_adj = get_total_revenue_adjustments(company_name, year) or 0
    return base + total_adj


# Some intentional *distractor* helpers ------------------------------------

def get_random_employee_headcount(company_name: str, year: int) -> int:
    """Return a synthetic employee headcount (irrelevant for revenue)."""
    # Very naive deterministic pseudo-random value just to keep things stable.
    seed = abs(hash((company_name, year))) % 900 + 100  # between 100 and 999
    return seed


__all__ = [
    "list_all_companies",
    "get_company_id",
    "get_years_with_revenue",
    "get_base_revenue",
    "list_revenue_adjustments",
    "get_total_revenue_adjustments",
    "get_net_revenue",
    "get_random_employee_headcount",  # distractor
]
