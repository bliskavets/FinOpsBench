import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
Augmented set of tools exposing *selected* slices of the synthetic_finance.db.
Each tool is a small, human-readable abstraction hiding raw SQL and providing
just enough information for an LLM-style agent to stitch together multi-hop
reasoning chains.

NOTE:  • Amounts stored in the DB follow the same units as in the generator:
           – property carrying amounts  …  million USD (float)
           – ARO component amounts      …  thousand USD (float)
        • Tools never expose raw SQL – they only return Python primitives.
"""

###############################################################################
# Low-level helpers (not intended to be called by the agent directly)
###############################################################################
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_conn():
    """Return a *readonly* connection to the synthetic finance sqlite DB."""
    # uri enforces read-only; makes accidental writes impossible in tool layer
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


###############################################################################
# Property-related tools – multi-step discovery of the required figure
###############################################################################

def search_properties(keyword: str) -> List[Tuple[int, str]]:
    """Return a list of (property_id, description) whose *description* matches
    the supplied keyword case-insensitively.  Allows the agent to *discover*
    which IDs may be relevant before asking for numerical data.
    """
    like_kw = f"%{keyword.lower()}%"
    query = """
        SELECT property_id, description FROM properties
        WHERE lower(description) LIKE ?
        ORDER BY property_id
    """
    with _get_conn() as conn:
        return conn.execute(query, (like_kw,)).fetchall()


def get_property_carrying_amount(property_id: int, year: int) -> Optional[float]:
    """Return the carrying amount (million USD) for the given *property_id* and
    *year*.  If no record exists, `None` is returned – allowing the agent to
    handle missing data gracefully.
    """
    query = (
        "SELECT carrying_million FROM property_carrying_amounts "
        "WHERE property_id = ? AND year = ?"
    )
    with _get_conn() as conn:
        row = conn.execute(query, (property_id, year)).fetchone()
        return None if row is None else float(row[0])


###############################################################################
# ARO roll-forward tools – component-level access
###############################################################################

def list_aro_components(year: int) -> List[str]:
    """Return the list of component names stored for the requested *year*.  This
    helps an agent to *inspect* what components are available before fetching
    concrete numbers.
    """
    query = "SELECT component FROM aro_components WHERE year = ? ORDER BY component"
    with _get_conn() as conn:
        rows = conn.execute(query, (year,)).fetchall()
        return [r[0] for r in rows]


def get_aro_component_amount(year: int, component: str) -> Optional[float]:
    """Return the amount (thousand USD) for the specified ARO *component* and
    *year*.  If not found, `None` is returned.
    """
    query = (
        "SELECT amount_thousand FROM aro_components "
        "WHERE year = ? AND component = ?"
    )
    with _get_conn() as conn:
        row = conn.execute(query, (year, component)).fetchone()
        return None if row is None else float(row[0])


###############################################################################
# Generic finance/math helper tools
###############################################################################

def convert_thousand_to_million(value_thousand: float) -> float:
    """Convert an amount expressed in thousands of USD ➔ millions of USD."""
    return value_thousand / 1_000.0


def convert_million_to_thousand(value_million: float) -> float:
    """Convert an amount expressed in millions of USD ➔ thousands of USD.
    Mostly a distractor – rarely needed for the core question.
    """
    return value_million * 1_000.0


def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """Return `part/whole` as a human-readable percentage string (e.g. "40.53%")."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage")
    pct = part / whole * 100.0
    return f"{pct:.{precision}f}%"

###############################################################################
# Noise / distractor tools – useful in other contexts but *not* for the answer
###############################################################################

def get_average_commodity_price(year: int, commodity: str) -> Optional[float]:
    """Return the synthetic average price (USD) for *commodity* in *year*.
    Irrelevant to the current question – potential trap.
    """
    query = (
        "SELECT avg_price FROM commodity_prices "
        "WHERE year = ? AND commodity = ?"
    )
    with _get_conn() as conn:
        row = conn.execute(query, (year, commodity)).fetchone()
        return None if row is None else float(row[0])


def list_equity_transactions(min_year: int = 2015, max_year: int = 2019) -> List[Tuple[int, int, int, float]]:
    """Return a list of synthetic equity transactions between *min_year* and
    *max_year* (inclusive).  Another irrelevant distractor.
    """
    query = (
        "SELECT year, shares_issued, proceeds_million FROM equity_transactions "
        "WHERE year BETWEEN ? AND ? ORDER BY year"
    )
    with _get_conn() as conn:
        return conn.execute(query, (min_year, max_year)).fetchall()
