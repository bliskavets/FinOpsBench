from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers implemented in *tools_augmented.py* as
smolagents-compatible tools so that *agent_runner.py* can import a single list
(`TOOLS`) and run an LLM agent using its own logic.

Each helper is wrapped with the `@tool` decorator re-exported from
`smolagents.tools` so that the agent can discover, plan and invoke them during
reasoning.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_financial_item_amount,
    convert_million_to_billion,
    list_turnover_assumptions,
    get_turnover_by_description,
    compute_quarterly_cash_flow,
    get_total_segment_receivables,
)

###############################################################################
#                            Tool wrappers                                    #
###############################################################################


@_make_tool
def get_financial_item_amount_tool(year: int, item: str, units: str = "billion") -> float:  # noqa: D401,E501
    """Return the numeric value of a financial *item* for a given fiscal year.

    Args:
        year: Fiscal year (e.g., 2011).
        item: Line-item name such as ``"receivables_collected"``.
        units: Desired output units – either ``"million"`` or ``"billion"``
            (default "billion").

    Returns:
        The requested amount expressed in the desired units.
    """
    return get_financial_item_amount(year, item, units=units)


@_make_tool
def convert_million_to_billion_tool(amount_million: float) -> float:
    """Convert a value from millions of USD to billions, rounded to 1 dp.

    Args:
        amount_million: Amount expressed in millions of US-dollars.

    Returns:
        Same monetary amount expressed in billions of US-dollars.
    """
    return convert_million_to_billion(amount_million)


@_make_tool
def list_turnover_assumptions_tool() -> List[Dict]:
    """List all predefined turnover assumptions available in the dataset.

    Returns:
        A list of dictionaries with keys ``id``, ``description`` and
        ``turns_per_year``.
    """
    return list_turnover_assumptions()


@_make_tool
def get_turnover_by_description_tool(keyword: str) -> float:
    """Return the turnover rate whose description contains *keyword*.

    Args:
        keyword: Case-insensitive substring to search for (e.g.,
            "railroad receivable").

    Returns:
        The turnover figure (turns per year) corresponding to the first match.
    """
    return get_turnover_by_description(keyword)


@_make_tool
def compute_quarterly_cash_flow_tool(annual_receivables_billion: float, turnover: float) -> float:  # noqa: E501
    """Compute expected cash inflow over a single quarter.

    Args:
        annual_receivables_billion: Annual receivables amount in billions USD.
        turnover: Number of receivable turns per year.

    Returns:
        Cash inflow for one quarter, in billions USD (rounded to 1 dp).
    """
    return compute_quarterly_cash_flow(annual_receivables_billion, turnover)


@_make_tool
def get_total_segment_receivables_tool(year: int, units: str = "million") -> float:  # noqa: E501
    """Return the sum of segment-level receivables for a given year.

    Args:
        year: Fiscal year (e.g., 2011).
        units: Either ``"million"`` or ``"billion"`` (default "million").

    Returns:
        The consolidated segment receivables in the requested units.
    """
    return get_total_segment_receivables(year, units=units)

###############################################################################
#                              Public export                                  #
###############################################################################

TOOLS = [
    get_financial_item_amount_tool,
    convert_million_to_billion_tool,
    list_turnover_assumptions_tool,
    get_turnover_by_description_tool,
    compute_quarterly_cash_flow_tool,
    get_total_segment_receivables_tool,  # included even if not essential
]
