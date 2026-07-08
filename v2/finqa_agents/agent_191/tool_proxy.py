from __future__ import annotations

"""tool_proxy.py – Expose the domain helpers located in *tools_augmented.py*
as SmolAgents-compatible tools.

agent_runner.py simply does

    from tool_proxy import TOOLS

Therefore the only public contract we must satisfy is to provide a list named
`TOOLS` that contains callables decorated with `smolagents.tools.tool`.

Every tool wrapper here is a paper-thin shim around the real function; its
purpose is only to add a docstring in the format expected by the *smolagents*
`@tool` decorator so that the library can automatically build the JSON schema
passed to the OpenAI chat-model.
"""

from typing import List, Dict, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level helpers coming from the synthetic finance environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_ratio_id,
    get_ratio_value,
    compute_percent_change,
    format_percentage,
    get_ratio_history_for_company,
    get_macro_indicators,
)

###############################################################################
# 🛠️  Core tools (needed for the optimal reasoning path)                    #
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric identifier for a company.

    Args:
        company_name: Exact company name as stored in the database
            (for example, "Entergy").

    Returns:
        The primary-key integer of the company or *None* if no matching row
        exists.
    """

    return get_company_id(company_name)


@_make_tool
def get_ratio_id_tool(ratio_name: str) -> Optional[int]:
    """Return the internal numeric identifier for a financial ratio.

    Args:
        ratio_name: Short ratio code such as ``"debt_to_capital"``.

    Returns:
        The primary-key integer of the ratio or *None* if the ratio cannot be
        found.
    """

    return get_ratio_id(ratio_name)


@_make_tool
def get_ratio_value_tool(ratio_id: int, company_id: int, year: int) -> Optional[float]:
    """Fetch the stored value of *ratio_id* for *company_id* in *year*.

    Args:
        ratio_id: Numeric identifier of the ratio (see ``get_ratio_id_tool``).
        company_id: Numeric identifier of the company (see ``get_company_id_tool``).
        year: Fiscal year whose ratio value is requested (e.g. 2013).

    Returns:
        The ratio value as a ``float`` or *None* if the row is missing.
    """

    return get_ratio_value(ratio_id, company_id, year)


@_make_tool
def compute_percent_change_tool(new_value: float, old_value: float, absolute: bool = True) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer data point (numerator).
        old_value: The older data point (denominator).
        absolute: If ``True`` (default) the sign of the change is dropped; if
            ``False`` the sign is preserved.

    Returns:
        The percent change expressed as a float – e.g. ``1.38`` means *1.38%*.
    """

    return compute_percent_change(new_value, old_value, absolute)


@_make_tool
def format_percentage_tool(value: float, precision: int = 2) -> str:
    """Format *value* as a human readable percentage string.

    Args:
        value: Numeric percentage value (e.g. ``1.379``).
        precision: Number of decimal places to keep (default ``2``).

    Returns:
        A string such as ``"1.38%"``.
    """

    return format_percentage(value, precision)

###############################################################################
# 🛠️  Optional / distractor tools                                           #
###############################################################################


@_make_tool
def get_ratio_history_for_company_tool(ratio_name: str, company_name: str) -> List[Tuple[int, float]]:
    """Return the entire time series for *ratio_name* and *company_name*.

    Although this tool is **not required** for the optimal solution, it gives
    the agent access to additional contextual data which can be useful during
    exploration.

    Args:
        ratio_name: Short name of the financial ratio (e.g. ``"current_ratio"``).
        company_name: Exact name of the company (e.g. ``"Entergy"``).

    Returns:
        A list of tuples ``[(year, value), …]`` ordered by fiscal year.  Each
        ``value`` is a ``float``.
    """

    return get_ratio_history_for_company(ratio_name, company_name)


@_make_tool
def get_macro_indicators_tool(year: int) -> Optional[Dict[str, float]]:
    """Return macro-economic indicators for *year* (noise tool).

    Args:
        year: Calendar year for which GDP growth and inflation are requested.

    Returns:
        A dictionary ``{"gdp_growth": float, "inflation": float}`` or *None*
        if the year is absent from the table.
    """

    return get_macro_indicators(year)

###############################################################################
# Public list consumed by *agent_runner.py*                                  #
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_ratio_id_tool,
    get_ratio_value_tool,
    compute_percent_change_tool,
    format_percentage_tool,
    # – Optional / distractor –
    get_ratio_history_for_company_tool,
    get_macro_indicators_tool,
]
