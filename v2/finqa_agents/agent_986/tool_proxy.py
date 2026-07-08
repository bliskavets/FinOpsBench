from __future__ import annotations

"""tool_proxy.py – exposes helper functions from tools_augmented.py as
smolagents-compatible tools.

The *agent_runner.py* script imports the symbol ``TOOLS`` from this module and
passes it to a `ToolCallingAgent`.  Each element of ``TOOLS`` **must** therefore
be a function that has been decorated with ``@smolagents.tools.tool`` so that
smolagents can automatically derive the JSON schema and make the tool
available to the language-model agent.

The functional logic itself lives in *tools_augmented.py*; the wrappers below
are only thin shims that satisfy smolagents’ interface requirements.
"""

from typing import List

from tools_augmented import (
    list_primary_obligation_categories,
    resolve_category_alias,
    get_total_for_category,
    get_grand_contractual_total,
    get_bucket_amount,
    compute_ratio,
    ratio_to_percentage,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (required for the optimal reasoning chain)
###############################################################################


@_make_tool
def list_primary_obligation_categories_tool() -> List[str]:
    """Return the canonical names of all *primary* contractual-obligation categories.

    Args:
        None

    Returns:
        List[str]: Example – ["long-term debt", "operating leases", …].
    """

    return list_primary_obligation_categories()


@_make_tool
def resolve_category_alias_tool(alias: str) -> str:
    """Resolve *alias* to its canonical obligation-category name.

    Args:
        alias (str): A shorthand such as "purchase" or "operating".

    Returns:
        str: The full category name stored in the database, e.g. "purchase obligations".
    """

    return resolve_category_alias(alias)


@_make_tool
def get_total_for_category_tool(category_name: str) -> int:
    """Return the total amount (all maturities) for *category_name*.

    Args:
        category_name (str): Canonical category name or an accepted alias.

    Returns:
        int: Dollar amount expressed in *millions*.
    """

    return get_total_for_category(category_name)


@_make_tool
def get_grand_contractual_total_tool() -> int:
    """Return the grand total across all contractual-obligation categories.

    Args:
        None

    Returns:
        int: Dollar amount expressed in *millions*.
    """

    return get_grand_contractual_total()

###############################################################################
# Supplementary / distraction tools (not strictly required for the answer)
###############################################################################


@_make_tool
def get_bucket_amount_tool(category_name: str, term_bucket: str) -> int:
    """Return the amount for *category_name* within *term_bucket*.

    Args:
        category_name (str): Canonical category name or alias.
        term_bucket (str): One of "<1y", "1-3y", "4-5y", ">5y".

    Returns:
        int: Dollar amount (millions) for that bucket.
    """

    return get_bucket_amount(category_name, term_bucket)


@_make_tool
def compute_ratio_tool(numerator: int, denominator: int) -> float:
    """Compute *numerator / denominator*.

    Args:
        numerator (int): Dividend.
        denominator (int): Divisor (must be non-zero).

    Returns:
        float: Raw ratio as a floating-point number.
    """

    return compute_ratio(numerator, denominator)


@_make_tool
def ratio_to_percentage_tool(ratio: float, digits: int = 1) -> float:
    """Convert *ratio* into a percentage rounded to *digits* decimal places.

    Args:
        ratio (float): Value such as 0.447.
        digits (int, optional): Number of decimal places (default 1).

    Returns:
        float: Percentage representation (e.g. 44.7).
    """

    return ratio_to_percentage(ratio, digits)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_primary_obligation_categories_tool,
    resolve_category_alias_tool,
    get_total_for_category_tool,
    get_grand_contractual_total_tool,
    get_bucket_amount_tool,
    compute_ratio_tool,
    ratio_to_percentage_tool,
]
