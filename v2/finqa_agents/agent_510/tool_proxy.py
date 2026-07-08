from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions defined in *tools_augmented.py*
so that they can be consumed by HuggingFace's *smolagents* library.

Each low-level function is wrapped with the `@tool` decorator (imported as
`_make_tool`) which converts a plain Python callable into a *smolagents* Tool
object whose JSON schema can be inferred automatically from the docstring.

The list `TOOLS` is what `agent_runner.py` imports and passes to
`ToolCallingAgent`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_company_names,
    get_company_id,
    get_cash_flow_component_millions,
    get_planned_capital_investment_billions,
    compute_free_cash_flow_millions,
    convert_millions_to_billions,
    calculate_percentage,
    get_average_operating_cash_flow,  # distractor – still exposed
)

###############################################################################
#  Wrap every function from *tools_augmented.py* that appears in its TOOLS    #
#  registry so the agent can call them.                                       #
###############################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return the names of every company stored in the synthetic DB.

    Args:
        None
    Returns:
        List[str]: Company names sorted alphabetically.
    """

    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a *company_name* into its internal numeric identifier.

    Args:
        company_name (str): Exact name of the company as stored in the DB.
    Returns:
        Optional[int]: Internal company id, or ``None`` if the name is unknown.
    """

    return get_company_id(company_name)


@_make_tool
def get_cash_flow_component_millions_tool(
    company_id: int, year: int, component: str
) -> Optional[float]:
    """Retrieve a single cash-flow component value (USD millions).

    Args:
        company_id (int): Internal id of the company.
        year (int): Fiscal year (e.g. 2012).
        component (str): One of ``"operating_activities"``,
            ``"investing_activities"`` or ``"dividends_paid"``.
    Returns:
        Optional[float]: Magnitude in millions, or ``None`` if not found.
    """

    return get_cash_flow_component_millions(company_id, year, component)


@_make_tool
def get_planned_capital_investment_billions_tool(
    company_id: int, year: int
) -> Optional[float]:
    """Return the *planned* capital investment (billions) for a given year.

    Args:
        company_id (int): Internal company identifier.
        year (int): Fiscal year (e.g. 2013).
    Returns:
        Optional[float]: Planned cap-ex in billions, or ``None`` if absent.
    """

    return get_planned_capital_investment_billions(company_id, year)


@_make_tool
def compute_free_cash_flow_millions_tool(
    operating_mil: float, investing_mil: float, dividends_mil: float
) -> float:
    """Compute free cash flow (millions) from its components.

    Args:
        operating_mil (float): Operating cash flow (millions, positive inflow).
        investing_mil (float): Investing cash flow (millions, magnitude only).
        dividends_mil (float): Dividends paid (millions).
    Returns:
        float: Free cash flow expressed in millions of USD.
    """

    return compute_free_cash_flow_millions(operating_mil, investing_mil, dividends_mil)


@_make_tool
def convert_millions_to_billions_tool(amount_millions: float) -> float:
    """Convert a dollar amount from millions to billions.

    Args:
        amount_millions (float): Amount in millions.
    Returns:
        float: Equivalent amount in billions.
    """

    return convert_millions_to_billions(amount_millions)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Return what percent *numerator* represents of *denominator*.

    Args:
        numerator (float): Value that will form the percentage's numerator.
        denominator (float): Reference value – must be non-zero.
    Returns:
        float: (numerator / denominator) × 100.
    """

    return calculate_percentage(numerator, denominator)


# ---------------------------------------------------------------------------
# Distractor / enrichment tool – not needed for the optimal reasoning path.
# ---------------------------------------------------------------------------


@_make_tool
def get_average_operating_cash_flow_tool(
    company_id: int, start_year: int, end_year: int
) -> Optional[float]:
    """Return average operating cash flow across a year range (millions USD).

    Args:
        company_id (int): Internal company identifier.
        start_year (int): First year of the range (inclusive).
        end_year (int): Last year of the range (inclusive).
    Returns:
        Optional[float]: Average operating cash flow (millions) or ``None``.
    """

    return get_average_operating_cash_flow(company_id, start_year, end_year)


###############################################################################
# Registry – this is what `agent_runner.py` expects to import.                #
###############################################################################

TOOLS = [
    list_company_names_tool,
    get_company_id_tool,
    get_cash_flow_component_millions_tool,
    get_planned_capital_investment_billions_tool,
    compute_free_cash_flow_millions_tool,
    convert_millions_to_billions_tool,
    calculate_percentage_tool,
    # distractor
    get_average_operating_cash_flow_tool,
]
