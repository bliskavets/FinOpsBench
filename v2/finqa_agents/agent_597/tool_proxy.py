from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Proxy module that exposes the domain-specific helper functions from
``tools_augmented.py`` as *smolagents*-compatible tools.

The list called ``TOOLS`` is imported by *agent_runner.py* and therefore must
contain every callable the language-model agent is allowed to invoke.

We simply wrap each underlying helper with the ``@tool`` decorator shipped
with *smolagents*, thereby generating the metadata that the agent needs to
build correct JSON tool calls.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_companies,
    get_company_id,
    fetch_maturity_components,
    compute_bucket_total,
    compute_company_total_maturities,
    compute_percentage,
    fetch_random_company_maturity,  # distractor – not required but exposed
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_available_companies_tool() -> List[str]:
    """Return the names of all companies present in the database.

    Args:
        None – this tool takes no arguments.

    Returns:
        A list of company names (strings).
    """

    return list_available_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate *company_name* into its internal numeric id.

    Args:
        company_name: Full legal name of the company (case-insensitive).

    Returns:
        Integer primary-key that represents the company inside the database.
    """

    return get_company_id(company_name)


@_make_tool
def fetch_maturity_components_tool(company_id: int, bucket_label: str) -> Dict[str, float]:
    """Return the maturity *component* breakdown for a bucket.

    Args:
        company_id: Numeric identifier of the company.
        bucket_label: Bucket such as "2019" or "total" (case-insensitive).

    Returns:
        Mapping from component type (e.g. "debt", "lease") to amount in
        *millions of U.S. dollars*.
    """

    return fetch_maturity_components(company_id, bucket_label)


@_make_tool
def compute_bucket_total_tool(company_id: int, bucket_label: str) -> float:
    """Return the **sum** of all maturity components for the given bucket.

    Args:
        company_id: Numeric company id.
        bucket_label: Bucket label (e.g., "2019", "total").

    Returns:
        Amount in millions of USD.
    """

    return compute_bucket_total(company_id, bucket_label)


@_make_tool
def compute_company_total_maturities_tool(company_id: int) -> float:
    """Return the grand-total future maturities for the company.

    Args:
        company_id: Numeric id of the company.

    Returns:
        Total amount of future maturities (millions USD).
    """

    return compute_company_total_maturities(company_id)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Format *part* / *whole* as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value – must be non-zero.
        decimals: Number of decimal places to include (default 1).

    Returns:
        Percentage formatted like "16.2%".
    """

    return compute_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Distractor helper – included to mirror the original tool surface.
# ---------------------------------------------------------------------------

@_make_tool
def fetch_random_company_maturity_tool(bucket_label: str) -> float:
    """Return the bucket total for a randomly selected company (irrelevant).

    Args:
        bucket_label: Maturity bucket label, e.g., "2019".

    Returns:
        Bucket total for a random airline (float, millions USD).
    """

    return fetch_random_company_maturity(bucket_label)


###############################################################################
# Public list imported by agent_runner.py
###############################################################################

TOOLS = [
    list_available_companies_tool,
    get_company_id_tool,
    fetch_maturity_components_tool,
    compute_bucket_total_tool,
    compute_company_total_maturities_tool,
    compute_percentage_tool,
    fetch_random_company_maturity_tool,  # distractor still exposed
]
