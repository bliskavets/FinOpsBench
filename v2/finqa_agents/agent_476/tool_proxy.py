from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the *domain* helpers defined in tools_augmented.py as `smolagents` tools
so that agent_runner.py can import a single `TOOLS` list and pass it to the
ToolCallingAgent.

Every function below is a very thin wrapper around its counterpart in
`tools_augmented.py`; the only extra logic is the `@tool` decoration that turns
it into a structured tool for the *smolagents* runtime.
"""

from typing import List, Optional

from tools_augmented import (
    list_lease_categories,
    list_period_labels,
    list_aggregate_periods,
    get_period_id,
    get_amount_thousands,
    get_random_period_sample,
    get_total_by_category,
)

# The decorator that converts a plain Python function into a smolagents Tool
from smolagents.tools import tool as _make_tool

###############################################################################
# Core, task-relevant tools
###############################################################################


@_make_tool
def list_lease_categories_tool() -> List[str]:
    """Return the names of all lease categories available in the dataset.

    Example output: ["operating", "finance", "short-term"].
    """

    return list_lease_categories()


@_make_tool
def list_period_labels_tool(include_aggregates: bool = True) -> List[str]:
    """Return the human-readable period labels.

    Args:
        include_aggregates: When *True* the list also contains the summary rows
            (e.g. "total future minimum lease payments").  When *False* only
            the discrete yearly buckets ("2012", "2013", …) are returned.
    Returns:
        Ordered list of labels.
    """

    return list_period_labels(include_aggregates)


@_make_tool
def list_aggregate_periods_tool() -> List[str]:
    """Return labels that correspond to *aggregate* (summary) periods only."""

    return list_aggregate_periods()


@_make_tool
def get_period_id_tool(label: str) -> int:
    """Translate a period *label* (e.g. "2012") into its internal numeric id.

    Args:
        label: Period label exactly as it appears in the disclosure table.
    Returns:
        Integer period_id.
    """

    return get_period_id(label)


@_make_tool
def get_amount_thousands_tool(period_id: int, category_name: str) -> int:
    """Return the lease-payment amount (in thousands) for a given period & category.

    Args:
        period_id: Numeric identifier obtained from `get_period_id`.
        category_name: Lease category (e.g. "operating").
    Returns:
        Monetary amount expressed in *thousands* of USD.
    """

    return get_amount_thousands(period_id, category_name)

###############################################################################
# Supplementary / distraction tools – present to mirror tools_augmented.py, but
# they are *not* required for the optimal reasoning path.
###############################################################################


@_make_tool
def get_random_period_sample_tool(n: int = 3) -> List[str]:
    """Return *n* random period labels (utility / distraction helper).

    Args:
        n: Number of random labels to return (default: 3).
    Returns:
        List with *n* randomly selected period labels.
    """

    return get_random_period_sample(n)


@_make_tool
def get_total_by_category_tool(category_name: str) -> Optional[int]:
    """Attempt to return an aggregate total for the specified lease category.

    Args:
        category_name: Lease category (e.g. "operating").
    Returns:
        Amount in thousands if a single matching aggregate is found, else None.
    """

    return get_total_by_category(category_name)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_lease_categories_tool,
    list_period_labels_tool,
    list_aggregate_periods_tool,
    get_period_id_tool,
    get_amount_thousands_tool,
    get_random_period_sample_tool,
    get_total_by_category_tool,
]
