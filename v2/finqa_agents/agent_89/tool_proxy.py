from __future__ import annotations

"""tool_proxy.py
Expose the exact same callable tools that exist in *tools_augmented.py* but in
 a form that HuggingFace *smolagents* can recognise (i.e. each function is
 decorated with `@smolagents.tools.tool`).  The list of decorated callables is
 exported as `TOOLS`, which is what `agent_runner.py` imports.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_year_id,
    get_debt_category_id,
    get_debt_maturity_amount,
    get_debt_total_amount,
    list_debt_categories,
    list_year_labels,
    summarise_interest_rate_derivatives,
)

###############################################################################
# Wrapper helpers – every callable below mirrors one function from
# *tools_augmented.py* but is annotated with @_make_tool so that the LLM agent
# can invoke it via the Tool Calling interface.
###############################################################################

@_make_tool
def get_year_id_tool(year_label: str) -> int:
    """Return the internal identifier for a given year label.

    Args:
        year_label: A year label exactly as stored in the database, for example
            "2015" or "thereafter".

    Returns:
        The surrogate primary-key integer representing this year inside the
        database.
    """
    return get_year_id(year_label)


@_make_tool
def get_debt_category_id_tool(category_name: str) -> int:
    """Return the internal identifier for a debt category.

    Args:
        category_name: The debt category name (e.g. "non-recourse").

    Returns:
        The surrogate primary-key integer representing this debt category.
    """
    return get_debt_category_id(category_name)


@_make_tool
def get_debt_maturity_amount_tool(year_id: int, category_id: int) -> int:
    """Return how much debt matures in a given year for a given category.

    Args:
        year_id: The numeric ID obtained from `get_year_id_tool`.
        category_id: The numeric ID obtained from `get_debt_category_id_tool`.

    Returns:
        Amount of debt maturing in USD *millions* for the specified year &
        category.
    """
    return get_debt_maturity_amount(year_id, category_id)


@_make_tool
def get_debt_total_amount_tool(category_id: int) -> int:
    """Return total outstanding debt for a category.

    Args:
        category_id: The numeric ID for the desired debt category.

    Returns:
        Total outstanding amount (USD millions) for that category.
    """
    return get_debt_total_amount(category_id)


# ----------------------------- Helper / info tools ---------------------------

@_make_tool
def list_debt_categories_tool() -> List[str]:
    """List all debt category names available in the database.

    Returns:
        A list of debt category names sorted alphabetically.
    """
    return list_debt_categories()


@_make_tool
def list_year_labels_tool() -> List[str]:
    """List all year labels stored in the database.

    Returns:
        A list containing year labels such as "2012", "2013", … "thereafter".
    """
    return list_year_labels()


@_make_tool
def summarise_interest_rate_derivatives_tool() -> List[Tuple[str, int, float, int]]:
    """Return a summary of interest-rate derivative positions (distraction).

    Returns:
        A list of tuples `(type, notional_millions, fixed_rate, expiry_year)`.
        This information is *not* necessary for answering the target question
        but is exposed to create a more realistic, noisy environment.
    """
    return summarise_interest_rate_derivatives()


###############################################################################
# PUBLIC REGISTRY -------------------------------------------------------------
###############################################################################

TOOLS = [
    get_year_id_tool,
    get_debt_category_id_tool,
    get_debt_maturity_amount_tool,
    get_debt_total_amount_tool,
    list_debt_categories_tool,
    list_year_labels_tool,
    summarise_interest_rate_derivatives_tool,
]
