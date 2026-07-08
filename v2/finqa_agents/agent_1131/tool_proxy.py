from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Bridge module that adapts the *domain* helper functions implemented in
``tools_augmented.py`` so that they can be consumed by HuggingFace
🤗 *smolagents*.

For every primitive function we import the real implementation and then expose
an identically-named wrapper that is decorated with
``smolagents.tools.tool``.  The decorator autogenerates the JSON schema needed
by the LLM for tool calling.  Finally we publish the wrappers in the TOOLS list
so that ``agent_runner.py`` can wire them into a ``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id,
    get_investment_type_id,
    get_investment_amount,
    calculate_ratio,
    list_companies,
    list_investment_types,
    get_company_yearly_totals,
)

###############################################################################
# Wrapper functions – each must have a rich docstring for schema extraction  #
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:  # type: ignore[valid-type]
    """Return the internal identifier for a company.

    Args:
        company_name (str): Official company name – e.g. "ETBH".

    Returns:
        int: Primary-key identifier used in the database.
    """
    return get_company_id(company_name)


@_make_tool
def get_investment_type_id_tool(type_name: str) -> int:  # type: ignore[valid-type]
    """Return the identifier for an investment type.

    Args:
        type_name (str): Investment type – e.g. "FHLB stock".

    Returns:
        int: Primary-key identifier for the investment type.
    """
    return get_investment_type_id(type_name)


@_make_tool
def get_investment_amount_tool(company_id: int, type_id: int, year: int) -> float:  # type: ignore[valid-type]
    """Fetch the amount (in millions USD) for a company × type × year triple.

    Args:
        company_id (int): ID from ``get_company_id_tool``.
        type_id (int): ID from ``get_investment_type_id_tool``.
        year (int): Calendar year (e.g. 2013).

    Returns:
        float: Amount expressed in millions of U.S. dollars.
    """
    return get_investment_amount(company_id, type_id, year)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:  # type: ignore[valid-type]
    """Divide *numerator* by *denominator* (no rounding applied).

    Args:
        numerator (float): The dividend in the calculation.
        denominator (float): The divisor in the calculation.

    Returns:
        float: ``numerator / denominator``.
    """
    return calculate_ratio(numerator, denominator)


# -------------------------- Supplementary helpers ---------------------------

@_make_tool
def list_companies_tool() -> List[str]:  # type: ignore[valid-type]
    """List all companies available in the dataset.

    Returns:
        List[str]: Alphabetically sorted company names.
    """
    return list_companies()


@_make_tool
def list_investment_types_tool() -> List[str]:  # type: ignore[valid-type]
    """List every investment type present in the dataset.

    Returns:
        List[str]: Investment type names.
    """
    return list_investment_types()


@_make_tool
def get_company_yearly_totals_tool(company_name: str, year: int) -> float:  # type: ignore[valid-type]
    """Return the sum of *all* investments for a company in a given year.

    Args:
        company_name (str): Company name – e.g. "ETBH".
        year (int): Calendar year – e.g. 2013.

    Returns:
        float: Aggregate amount in millions of USD.
    """
    return get_company_yearly_totals(company_name, year)


###############################################################################
# Public catalogue -----------------------------------------------------------
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_investment_type_id_tool,
    get_investment_amount_tool,
    calculate_ratio_tool,
    list_companies_tool,
    list_investment_types_tool,
    get_company_yearly_totals_tool,
]
