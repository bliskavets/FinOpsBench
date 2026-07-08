from __future__ import annotations

"""tool_proxy.py – bridge between tools_augmented.py and smolagents
--------------------------------------------------------------------
This module wraps every public helper in *tools_augmented.py* with the
`@smolagents.tools.tool` decorator so that they can be consumed by a
`ToolCallingAgent`.  The list called `TOOLS` (imported by agent_runner.py)
contains every such wrapped function in the order we consider most useful.

IMPORTANT:  The *smolagents* JSON-schema generator is strict about docstrings:
• Every parameter appearing in the function signature MUST be documented in
  an `Args:` section (Google-style) – otherwise an exception is raised.
• The `Returns:` section is also recommended for clarity.

All docstrings below therefore follow that convention.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export real business-logic from the augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_expenditure_buckets,
    list_capex_categories_by_bucket,
    get_capex_amount_raw,
    get_capex_amount_usd,
    get_fx_rate,
    get_random_noise_category,
)

###############################################################################
# smolagents-compatible wrappers
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of every fiscal year present in the dataset.

    Args:
    Returns:
        List[int]: Sorted list of four-digit years (e.g., ``[1999, 2000]``).
    """

    return list_available_years()


@_make_tool
def list_expenditure_buckets_tool() -> List[str]:
    """Return the distinct *bucket* labels assigned to expenditure categories.

    Args:
    Returns:
        List[str]: Examples – ``["capital", "operational"]``.
    """

    return list_expenditure_buckets()


@_make_tool
def list_capex_categories_by_bucket_tool(year: int, bucket: str) -> List[str]:
    """List CAPEX category names that belong to *bucket* and have a record for *year*.

    Args:
        year (int): Four-digit fiscal year (e.g., 2002).
        bucket (str): Bucket label such as ``"capital"``.
    Returns:
        List[str]: Alphabetically-sorted list of category names.
    """

    return list_capex_categories_by_bucket(year, bucket)


@_make_tool
def get_capex_amount_raw_tool(year: int, category_name: str) -> Tuple[int, str]:
    """Return the amount stored in the DB (in thousands) plus its currency code.

    Args:
        year (int): Fiscal year (e.g., 2002).
        category_name (str): Category label (case-insensitive).
    Returns:
        Tuple[int, str]: ``(amount_thousands, currency_code)``.
    """

    return get_capex_amount_raw(year, category_name)


@_make_tool
def get_capex_amount_usd_tool(year: int, category_name: str) -> int:
    """Return the CAPEX amount converted to thousands of USD.

    Args:
        year (int): Fiscal year (e.g., 2002).
        category_name (str): Category label (case-insensitive).
    Returns:
        int: Amount in thousands of USD after currency conversion (if needed).
    """

    return get_capex_amount_usd(year, category_name)


@_make_tool
def get_fx_rate_tool(year: int, currency: str) -> float:
    """Fetch the FX rate (currency → USD) for the specified year.

    Args:
        year (int): Fiscal year (e.g., 2002).
        currency (str): ISO currency code such as ``"EUR"``.
    Returns:
        float: FX rate to convert *currency* into USD.
    """

    return get_fx_rate(year, currency)


@_make_tool
def get_random_noise_category_tool(year: int) -> str:
    """Return a random expenditure category for *year* that is NOT a core one.

    Args:
        year (int): Fiscal year (e.g., 2002).
    Returns:
        str: A random (distractor) category name.
    """

    return get_random_noise_category(year)


# ---------------------------------------------------------------------------
# Public list expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_years_tool,
    list_expenditure_buckets_tool,
    list_capex_categories_by_bucket_tool,
    get_capex_amount_raw_tool,
    get_capex_amount_usd_tool,
    get_fx_rate_tool,
    get_random_noise_category_tool,
]
