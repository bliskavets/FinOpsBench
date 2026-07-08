from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions from ``tools_augmented.py`` as *smolagents* tools
so that **agent_runner.py** can import the ``TOOLS`` list and pass it to the
LLM agent.

Every wrapper keeps the same signature as the underlying helper and provides a
fully-fledged Google-style docstring – this is **required** because
*smolagents* automatically turns the docstrings into JSON-schemas.  A missing
parameter description causes a ``DocstringParsingException`` (exactly what the
traceback we just saw was complaining about).
"""

from pathlib import Path
from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 0️⃣  Make sure the SQLite database exists so that the helpers can query it.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database

_DB_PATH = Path("synthetic_finance.db")
# Build / rebuild the DB once at import time (idempotent + cheap).
build_database(_DB_PATH)

# ---------------------------------------------------------------------------
# 1️⃣  Import the real business-logic helpers.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_total_mw,
    list_company_totals,
    get_company_energy_breakdown,
    sum_numbers,
    calculate_percentage,
    format_as_percentage,
)

###############################################################################
# 2️⃣  Thin wrapper functions decorated with @_make_tool                      #
###############################################################################

@_make_tool
def get_company_total_mw_tool(company_name: str, year: int = 2008) -> float:
    """Return the **owned & leased capability** (MW) for one company.

    Args:
        company_name: Exact company name (case-insensitive), e.g. "Entergy Louisiana".
        year: Fiscal year to query (defaults to **2008**).

    Returns:
        Capability expressed in megawatts.
    """
    return get_company_total_mw(company_name, year)


@_make_tool
def list_company_totals_tool(
    year: int = 2008, *, include_aggregate: bool = False
) -> List[Tuple[str, float]]:
    """List every company's total capability (MW) for a given year.

    Args:
        year: Fiscal year to inspect (default **2008**).
        include_aggregate: If *True* also include the special row called
            "total" that stores the pre-computed system aggregate.

    Returns:
        A list of ``(company_name, total_mw)`` tuples.
    """
    return list_company_totals(year, include_aggregate)


@_make_tool
def get_company_energy_breakdown_tool(company_name: str, year: int = 2008) -> Dict[str, float]:
    """Return a company's capability split by energy source (MW).

    Args:
        company_name: Exact name of the company (case-insensitive).
        year: Fiscal year to query (default **2008**).

    Returns:
        A dictionary mapping energy-source codes (e.g. ``"nuclear"``) to MW
        figures.  Mostly a *distraction* helper – not required for the optimal
        reasoning path.
    """
    return get_company_energy_breakdown(company_name, year)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: List of numeric values (``int`` or ``float``).

    Returns:
        The arithmetic sum of the supplied values.
    """
    return sum_numbers(values)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Compute a percentage and round it.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        decimals: Number of decimal places to round to (default **1**).

    Returns:
        Percentage value rounded to the requested precision.
    """
    return calculate_percentage(part, whole, decimals)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percent string, e.g. ``"26.5%"``.

    Args:
        value: Numeric percentage (e.g. ``26.5``).
        decimals: Number of decimal places to include (default **1**).

    Returns:
        Percentage string with a trailing ``"%"`` sign.
    """
    return format_as_percentage(value, decimals)

###############################################################################
# 3️⃣  Export the list expected by *agent_runner.py*                           #
###############################################################################

TOOLS = [
    get_company_total_mw_tool,
    list_company_totals_tool,
    get_company_energy_breakdown_tool,  # optional / distraction
    sum_numbers_tool,
    calculate_percentage_tool,
    format_as_percentage_tool,
]
