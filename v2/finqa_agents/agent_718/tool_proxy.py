from __future__ import annotations

"""tool_proxy.py – exposes the domain-specific helpers as *smolagents* tools.

The agent_runner.py script expects an importable module that provides a global
``TOOLS`` variable – a list containing the wrapped tool functions.  Each helper
below is a very thin, documented wrapper around the real implementation in
``tools_augmented.py``.  The ``@_make_tool`` decorator from *smolagents* turns
those plain Python callables into Tool objects that the LLM can invoke at run
-time.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers                                           
# ---------------------------------------------------------------------------
from tools_augmented import (
    compute_annual_amortization,
    describe_acquisition,
    get_intangible_amount,
    get_ppa_item_value,
    get_useful_life,
    list_acquisitions,
    list_intangible_categories,
    total_intangible_amount,
)

# ---------------------------------------------------------------------------
#                            Wrapper functions                               
# ---------------------------------------------------------------------------


@_make_tool
def compute_annual_amortization_tool(amount_millions: float, useful_life_years: int) -> float:
    """Return the annual straight-line amortisation expense.

    Args:
        amount_millions: Cost of the intangible asset, expressed in **millions** of
            US dollars.
        useful_life_years: Useful life of the asset in **years** (straight-line).

    Returns:
        Annual amortisation expense (in millions), truncated to one decimal place.
    """
    return compute_annual_amortization(amount_millions, useful_life_years)


@_make_tool
def describe_acquisition_tool(acquisition_name: str) -> str:
    """Return a concise textual description of *acquisition_name*.

    Args:
        acquisition_name: Exact name of the acquisition.

    Returns:
        Short narrative describing the acquisition.
    """
    return describe_acquisition(acquisition_name)


@_make_tool
def get_intangible_amount_tool(acquisition_name: str, category: str) -> float:
    """Return the carrying amount (in millions) for an intangible category.

    Args:
        acquisition_name: Name of the acquisition to inspect.
        category: Intangible-asset category (e.g., "customer-related").

    Returns:
        Amount in millions of US dollars for the requested category.
    """
    return get_intangible_amount(acquisition_name, category)


@_make_tool
def get_ppa_item_value_tool(acquisition_name: str, item: str) -> float:
    """Return the amount (in millions) of a PPA line item for an acquisition.

    Args:
        acquisition_name: Target acquisition.
        item: Purchase-price-allocation line item, such as "intangible assets".

    Returns:
        Amount in millions of US dollars corresponding to *item*.
    """
    return get_ppa_item_value(acquisition_name, item)


@_make_tool
def get_useful_life_tool(category: str) -> int:
    """Return the straight-line useful life (years) for an intangible category.

    Args:
        category: Intangible-asset category whose useful life is requested.

    Returns:
        Useful life in years (integer).
    """
    return get_useful_life(category)


@_make_tool
def list_acquisitions_tool() -> List[str]:
    """List the names of every acquisition stored in the database.

    Returns:
        Chronologically ordered list of acquisition names.
    """
    return list_acquisitions()


@_make_tool
def list_intangible_categories_tool(acquisition_name: str) -> List[str]:
    """List intangible-asset categories recognised in a given acquisition.

    Args:
        acquisition_name: Acquisition whose categories should be listed.

    Returns:
        Alphabetically sorted list of intangible-asset categories.
    """
    return list_intangible_categories(acquisition_name)


@_make_tool
def total_intangible_amount_tool(acquisition_name: str, categories: List[str]) -> float:
    """Return the combined amount (in millions) for several categories.

    Args:
        acquisition_name: Acquisition to analyse.
        categories: List of intangible-asset categories to sum.

    Returns:
        Total amount in millions of US dollars, rounded to two decimals.
    """
    return total_intangible_amount(acquisition_name, categories)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py                                     
# ---------------------------------------------------------------------------

TOOLS = [
    compute_annual_amortization_tool,
    describe_acquisition_tool,
    get_intangible_amount_tool,
    get_ppa_item_value_tool,
    get_useful_life_tool,
    list_acquisitions_tool,
    list_intangible_categories_tool,
    total_intangible_amount_tool,
]