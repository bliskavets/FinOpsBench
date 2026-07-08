from __future__ import annotations

"""tool_proxy.py
-----------------
Proxy layer that exposes the *tools* defined in ``tools_augmented.py`` to the
`smolagents` runtime that is used in ``agent_runner.py``.

Each public function in *tools_augmented* is wrapped with the
``@smolagents.tools.tool`` decorator so that the LLM-driven agent can discover
and invoke them.  The wrapper functions are extremely thin: they simply pass
all arguments through to the underlying implementation and return the result
unchanged.

The TOOLS list at the bottom of the file is what ``agent_runner.py`` imports
and hands over to the ``ToolCallingAgent`` constructor.
"""

from typing import Optional, List

from smolagents.tools import tool as _make_tool  # decorator to register tools

# ---------------------------------------------------------------------------
# Underlying business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_company_identifier,
    get_cumulative_value,
    compute_percentage_change,
    format_as_percentage,
    list_companies_in_sector,  # distractor tool
    get_dividend_per_share,    # distractor tool
)

# ---------------------------------------------------------------------------
# Thin wrapper functions (1-to-1 with the original tool funcs)
# ---------------------------------------------------------------------------

@_make_tool
def resolve_company_identifier_tool(name_or_alias: str) -> Optional[int]:
    """Return the *company_id* that corresponds to *name_or_alias*.

    This searches both canonical company names and any registered aliases in a
    case-insensitive manner.  If no match is found, ``None`` is returned.

    Args:
        name_or_alias: A company’s full name (e.g., "Teleflex Incorporated") or
            a shorthand alias (e.g., "teleflex").
    Returns:
        Integer *company_id* if found, otherwise ``None``.
    """
    return resolve_company_identifier(name_or_alias)


@_make_tool
def get_cumulative_value_tool(company_id: int, year: int) -> Optional[float]:
    """Fetch the cumulative *index_value* (base-100 total-return) for a company.

    Args:
        company_id: Internal numeric identifier obtained from
            ``resolve_company_identifier``.
        year: Fiscal year of interest (e.g., ``2013``).
    Returns:
        The cumulative value for the given company/year or ``None`` if absent.
    """
    return get_cumulative_value(company_id, year)


@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change from *start_value* to *end_value*.

    Formula: ``((end − start) / start) × 100``.

    Args:
        start_value: Starting numeric value.
        end_value:   Ending numeric value.
    Returns:
        Percentage change expressed as a plain ``float`` (not formatted).
    """
    return compute_percentage_change(start_value, end_value)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 0) -> str:
    """Format a numeric percentage as a human-readable string.

    Example: ``format_as_percentage(24.17, 2)`` → "24.17%".

    Args:
        value:     The numeric percentage to format.
        decimals:  Number of decimal places to include (default ``0``).
    Returns:
        The formatted percentage string with a trailing percent sign.
    """
    return format_as_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Distractor / non-essential tools – included for completeness
# ---------------------------------------------------------------------------

@_make_tool
def list_companies_in_sector_tool(sector: str) -> List[str]:
    """Return an alphabetically sorted list of company names in *sector*.

    Args:
        sector: Sector string, case-insensitive (e.g., "Health Care").
    Returns:
        List of company names operating in the requested sector.
    """
    return list_companies_in_sector(sector)


@_make_tool
def get_dividend_per_share_tool(company_id: int, year: int) -> Optional[float]:
    """Retrieve a company’s *dividend per share* for a given year.

    This information is *not* needed for the ROI task but is exposed to make
    the environment more realistic (and to potentially distract an agent).

    Args:
        company_id: Internal company identifier.
        year:       Fiscal year.
    Returns:
        Dividend-per-share value or ``None`` if unavailable.
    """
    return get_dividend_per_share(company_id, year)


# ---------------------------------------------------------------------------
# Exported list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    resolve_company_identifier_tool,
    get_cumulative_value_tool,
    compute_percentage_change_tool,
    format_as_percentage_tool,
    list_companies_in_sector_tool,
    get_dividend_per_share_tool,
]
