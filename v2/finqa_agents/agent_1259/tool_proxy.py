from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-finance toolbox to *smolagents* via the @_make_tool
wrapper.  The wrappers are intentionally thin: they forward every call to the
corresponding helper residing in *tools_augmented.py*.

The public contract required by *agent_runner.py* is a module-level variable
``TOOLS`` containing the list of decorated tool callables.
"""

from typing import List, Tuple

from tools_augmented import (
    list_companies,
    get_obligation_amount,
    list_obligation_types,
    list_obligations_for_company_year,
    compute_total_contractual_obligations,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Import the decorator – fall back to a no-op when *smolagents* is unavailable
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – offline safety net

    def _make_tool(fn):  # noqa: D401 – simple pass-through when stubbed
        return fn

# ---------------------------------------------------------------------------
# Thin wrappers exposed to the LLM
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company contained in the synthetic database.

    Returns:
        List[str]: Sorted list of company names.
    """

    return list_companies()


@_make_tool
def get_obligation_amount_tool(company_name: str, obligation_type: str, year: int) -> float:
    """Fetch a monetary amount (millions USD) for one obligation type.

    Args:
        company_name (str): Exact company name, e.g. ``"Citigroup"``.
        obligation_type (str): Obligation type, e.g. ``"long-term debt obligations"``.
        year (int): Four-digit calendar year.

    Returns:
        float: Amount expressed in **millions of U.S. dollars**.
    """

    return get_obligation_amount(company_name, obligation_type, year)


@_make_tool
def list_obligation_types_tool() -> List[str]:
    """Return every obligation-type name present in the database.

    Returns:
        List[str]: Sorted list of obligation-type strings.
    """

    return list_obligation_types()


@_make_tool
def list_obligations_for_company_year_tool(company_name: str, year: int) -> List[Tuple[str, float]]:
    """List all (obligation type, amount) pairs for a company & year.

    Args:
        company_name (str): Company name, case-insensitive.
        year (int): Four-digit year.

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(obligation_type, amount_mn_usd)``.
    """

    return list_obligations_for_company_year(company_name, year)


@_make_tool
def compute_total_contractual_obligations_tool(company_name: str, year: int) -> float:
    """Sum every contractual-obligation amount for the given company & year.

    Args:
        company_name (str): Target company.
        year (int): Calendar year.

    Returns:
        float: Aggregate amount in millions USD.
    """

    return compute_total_contractual_obligations(company_name, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Format ``part / whole`` as a percentage string.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value.
        decimals (int, optional): Number of decimal places. Defaults to 1.

    Returns:
        str: Percentage with trailing ``%`` sign, e.g. ``"67.8%"``.
    """

    return compute_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Public tool list expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_obligation_amount_tool,
    list_obligation_types_tool,
    list_obligations_for_company_year_tool,
    compute_total_contractual_obligations_tool,
    compute_percentage_tool,
]