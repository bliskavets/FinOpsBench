import sqlite3
from functools import lru_cache
from typing import List, Dict, Any

"""
A richer, higher-level toolset that operates on the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

Unlike the earlier, simpler API, no single helper exposes an already-computed
"total" row.  An agent must therefore combine multiple tools (e.g. iterate over
all property types for a fiscal year and aggregate the results) to reproduce
portfolio-wide figures.
"""

DB_PATH = "synthetic_finance.db"  # default location

###########################################################################
# Internal helpers (NOT exposed as public tools)                          #
###########################################################################

def _run_query(query: str, params: tuple = ()) -> List[tuple]:  # pragma: no cover
    """Execute a read-only SQL query and return the full result set."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    con.close()
    return rows

###########################################################################
# Public tool definitions                                                 #
###########################################################################


def list_fiscal_years() -> List[int]:
    """Return all distinct fiscal years for which portfolio data exist."""
    rows = _run_query(
        """SELECT DISTINCT fiscal_year FROM property_portfolio_stats ORDER BY fiscal_year"""
    )
    return [int(r[0]) for r in rows]


def list_property_types_for_year(fiscal_year: int) -> List[str]:
    """Return the property categories recorded for *fiscal_year* (lower-cased)."""
    rows = _run_query(
        """
        SELECT pt.name
        FROM property_portfolio_stats ps
        JOIN property_type pt ON pt.id = ps.property_type_id
        WHERE ps.fiscal_year = ?
        ORDER BY pt.name
        """,
        (fiscal_year,),
    )
    return [r[0].lower() for r in rows]


def get_num_properties(fiscal_year: int, property_type: str) -> int:
    """Return the *count* of properties for *property_type* in *fiscal_year*."""
    rows = _run_query(
        """
        SELECT ps.num_properties
        FROM property_portfolio_stats ps
        JOIN property_type pt ON pt.id = ps.property_type_id
        WHERE ps.fiscal_year = ? AND LOWER(pt.name) = LOWER(?)
        """,
        (fiscal_year, property_type),
    )
    if not rows:
        raise ValueError(f"No stats found for year={fiscal_year}, type='{property_type}'.")
    return int(rows[0][0])


def get_net_operating_income(fiscal_year: int, property_type: str) -> float:
    """Return NOI (dollars in thousands) for *property_type* in *fiscal_year*.

    Often useful but **not** required to answer the current question – may be
    a distraction for automated agents.
    """
    rows = _run_query(
        """
        SELECT ps.net_operating_income
        FROM property_portfolio_stats ps
        JOIN property_type pt ON pt.id = ps.property_type_id
        WHERE ps.fiscal_year = ? AND LOWER(pt.name) = LOWER(?)
        """,
        (fiscal_year, property_type),
    )
    if not rows:
        raise ValueError(f"No NOI data for year={fiscal_year}, type='{property_type}'.")
    return float(rows[0][0])


def get_percentage_noi(fiscal_year: int, property_type: str) -> float:
    """Return the share of NOI (in %) represented by *property_type* in *fiscal_year*."""
    rows = _run_query(
        """
        SELECT ps.percentage_noi
        FROM property_portfolio_stats ps
        JOIN property_type pt ON pt.id = ps.property_type_id
        WHERE ps.fiscal_year = ? AND LOWER(pt.name) = LOWER(?)
        """,
        (fiscal_year, property_type),
    )
    if not rows:
        raise ValueError(f"No percentage-NOI data for year={fiscal_year}, type='{property_type}'.")
    return float(rows[0][0])


# A convenience helper that can produce a *dict* with all numeric stats for
# a particular property type and year.  It bundles multiple columns together
# so that an agent may decide which figures are relevant.

def get_property_snapshot(fiscal_year: int, property_type: str) -> Dict[str, Any]:
    """Return a dict containing num_properties, NOI and percentage NOI for the slice."""
    rows = _run_query(
        """
        SELECT ps.num_properties, ps.net_operating_income, ps.percentage_noi
        FROM property_portfolio_stats ps
        JOIN property_type pt ON pt.id = ps.property_type_id
        WHERE ps.fiscal_year = ? AND LOWER(pt.name) = LOWER(?)
        """,
        (fiscal_year, property_type),
    )
    if not rows:
        raise ValueError(f"Snapshot unavailable for year={fiscal_year}, type='{property_type}'.")
    num_props, noi, pct_noi = rows[0]
    return {
        "num_properties": int(num_props),
        "net_operating_income": float(noi),
        "percentage_noi": float(pct_noi),
    }
