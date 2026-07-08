import sqlite3
from pathlib import Path
from typing import Optional, List, Tuple, Union

"""
------------------------------------------------------------------------
  tools_augmented.py
------------------------------------------------------------------------
High-level helper functions that offer SAFE, READ-ONLY access to the
*augmented* synthetic_finance.db which is produced by
synthetic_db_generator_augmented.py.

The schema is intentionally richer than the minimal version, therefore the
API surface is split into several small utilities so that an LLM agent must
chain multiple calls ( multi-hop reasoning ) in order to obtain the final
answer.

*** IMPORTANT CONVENTIONS ***
• All monetary figures are expressed in *millions of USD* (exactly as stored
  in the DB).
• All percentage figures are returned as raw percentage numbers – e.g. 33.2
  represents 33.2 % ( NOT the fractional 0.332 form ).
• The DB is opened in **immutable read-only** mode to prevent accidental
  writes.
"""

###############################################################################
# Internal helpers
###############################################################################

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _ro_connection() -> sqlite3.Connection:
    """Open the SQLite DB in read-only, immutable mode."""
    uri = f"file:{DB_PATH.as_posix()}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


###############################################################################
# COMPONENT-LEVEL LOOK-UPS ( first hop )
###############################################################################

def get_expense_component_id(component_name: str) -> Optional[int]:
    """Return the unique *component_id* that corresponds to *component_name*.
    If the component does not exist, ``None`` is returned.
    Example –>  get_expense_component_id("Fuel")  ⇒ 1
    """
    with _ro_connection() as con:
        cur = con.execute(
            """
            SELECT component_id
            FROM expense_components
            WHERE name = ?
            """,
            (component_name,),
        )
        row = cur.fetchone()
    return None if row is None else int(row[0])


def list_all_expense_components() -> List[str]:
    """Return a list with the *names* of all expense components present in
    the DB.  Mainly for exploration / distraction purposes."""
    with _ro_connection() as con:
        cur = con.execute("SELECT name FROM expense_components ORDER BY name;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


###############################################################################
# YEARLY EXPENSE DETAILS ( second hop )
###############################################################################

def get_component_amount_millions(year: int, *, component_id: int) -> Optional[float]:
    """Return *amount_millions* for the (year, component_id) pair."""
    with _ro_connection() as con:
        cur = con.execute(
            """
            SELECT amount_millions
            FROM yearly_expense_details
            WHERE year = ? AND component_id = ?
            """,
            (year, component_id),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_component_percent_of_total(year: int, *, component_id: int) -> Optional[float]:
    """Return *percent_total* for the (year, component_id) pair."""
    with _ro_connection() as con:
        cur = con.execute(
            """
            SELECT percent_total
            FROM yearly_expense_details
            WHERE year = ? AND component_id = ?
            """,
            (year, component_id),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def list_components_for_year(year: int) -> List[Tuple[str, float, float]]:
    """Return a list of tuples (component_name, amount_millions, percent_total)
    for *year*.  Primarily informational / red-herring helper.
    """
    with _ro_connection() as con:
        cur = con.execute(
            """
            SELECT c.name, y.amount_millions, y.percent_total
            FROM yearly_expense_details AS y
            JOIN expense_components AS c USING(component_id)
            WHERE y.year = ?
            ORDER BY c.component_id;
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [(str(n), float(a), float(p)) for (n, a, p) in rows]


###############################################################################
# DERIVATION / CALCULATION UTILITIES  ( third hop )
###############################################################################

def calculate_total_operating_expenses(
    component_amount_millions: Union[int, float], percent_of_total: Union[int, float]
) -> float:
    """Mathematically derive the *total* mainline operating expenses given
    a component's *absolute amount* and its *percentage contribution*.

        total = amount_millions / (percent_of_total / 100)
    """
    return float(component_amount_millions) / (float(percent_of_total) / 100.0)


###############################################################################
# FUEL SPECIFIC SHORTCUTS    ( convenience wrappers built on top of basics )
###############################################################################

FUEL_COMPONENT_NAME = "Fuel"


def get_fuel_expense_millions(year: int) -> Optional[float]:
    """Return fuel expense (in millions USD) for *year* using convenience
    wrapper that hides the component-ID indirection step."""
    comp_id = get_expense_component_id(FUEL_COMPONENT_NAME)
    if comp_id is None:
        return None
    return get_component_amount_millions(year, component_id=comp_id)


def get_fuel_percentage_of_total(year: int) -> Optional[float]:
    """Return the percentage that fuel represents out of total operating
    expenses in *year* ( e.g. 33.2 ==> 33.2 % )."""
    comp_id = get_expense_component_id(FUEL_COMPONENT_NAME)
    if comp_id is None:
        return None
    return get_component_percent_of_total(year, component_id=comp_id)


###############################################################################
# ADDITIONAL DISTRACTION / RED-HERRING TOOLS  ( the agent may waste calls :-) )
###############################################################################

def get_average_fuel_price_per_gallon(year: int) -> Optional[float]:
    """Return the *average price per gallon of jet fuel* for *year* (USD).
    Note: This figure is *NOT* required to answer the target question but is
    provided to enrich the toolset and potentially lure an agent into
    over-complicating its reasoning path."""
    with _ro_connection() as con:
        cur = con.execute(
            """
            SELECT avg_price_per_gallon
            FROM fuel_stats
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def estimate_total_operating_expenses_by_summing(year: int) -> Optional[float]:
    """Compute total operating expenses for *year* by summing ALL components.
    This is an ALTERNATIVE pathway that an agent might choose.  It is *less*
    efficient but yields the same number ( subject to rounding ). Returning
    None if the year is absent.
    """
    comps = list_components_for_year(year)
    if not comps:
        return None
    return sum(a for _n, a, _p in comps)
