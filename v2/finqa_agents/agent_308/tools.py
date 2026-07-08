import os
import sqlite3
from typing import List, Tuple

"""
A collection of domain-specific helper functions ("tools") that an agent can
invoke to reason about amortisation-related facts contained in the synthetic
finance database.

Each public function is a lightweight abstraction that hides the underlying
SQL details.  No tool exposes raw SQL execution; instead each tool fulfils a
well-defined information request that could form a step in the agent’s
multi-hop reasoning chain.

All numeric amounts are expressed in millions of USD, exactly as stored in the
source table.
"""

# Location of the SQLite database.  If the caller sets the env-var
# FINANCE_DB_PATH we respect it; otherwise we fall back to the default name
# used by the generator script.
DB_PATH = os.environ.get("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Internal helper – opens the database in read-only mode."""
    # uri trick to request read-only access; protects the DB if the agent code
    # is executed concurrently.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#  Primary tools that are genuinely useful for answering the question
# ---------------------------------------------------------------------------

def get_total_amortization(year: int) -> float:
    """Return the total amortisation expense for the given fiscal year (in $m)."""
    q = "SELECT amount_million FROM amortization_expense WHERE year = ?"
    with _get_connection() as con:
        cur = con.execute(q, (year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No amortisation data for year {year}")
    return float(row[0])


def list_amortization_breakdown(year: int) -> List[Tuple[str, float]]:
    """Return a list of (component, amount_million) tuples for the year supplied."""
    q = """
        SELECT component, amount_million
        FROM amortization_breakdown
        WHERE year = ?
    """
    with _get_connection() as con:
        cur = con.execute(q, (year,))
        rows = cur.fetchall()
    return [(str(r[0]), float(r[1])) for r in rows]


def get_component_amortization(year: int, component_keyword: str) -> float:
    """Return the amount for the first component whose description contains the
    provided keyword (case-insensitive).  Helpful when the agent already knows
    approximately which driver it is looking for (e.g. "term c-2")."""
    keyword_lower = component_keyword.lower()
    for comp, amt in list_amortization_breakdown(year):
        if keyword_lower in comp.lower():
            return amt
    raise ValueError(
        f"Component containing keyword '{component_keyword}' not found for {year}")


# ---------------------------------------------------------------------------
#  Supplementary / potentially distracting tools
#  (They make the environment richer but are not strictly necessary.)
# ---------------------------------------------------------------------------

def list_years_with_amortization_data() -> List[int]:
    """Return all fiscal years present in the amortization_expense table."""
    q = "SELECT year FROM amortization_expense ORDER BY year"
    with _get_connection() as con:
        cur = con.execute(q)
        rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def get_random_amortization_component(year: int) -> Tuple[str, float]:
    """Return an arbitrary component for the given year.  Mostly a distraction
    although it can serve as an exploration helper for an agent."""
    import random
    comps = list_amortization_breakdown(year)
    if not comps:
        raise ValueError(f"No amortization breakdown data for year {year}")
    return random.choice(comps)
