from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the augmented-finance helper functions defined in ``tools_augmented.py``
as *smolagents* compatible tools.  Each helper is wrapped with the
``@tool`` decorator so that the agent can call it via the normal
function-calling interface.

IMPORTANT:  The *smolagents* JSON-schema builder is very strict – every
parameter referenced in a function signature **must** be documented in the
``Args:`` section of the docstring (Google-style).  Likewise the return value
needs a ``Returns:`` description.  Failing to do so raises
``DocstringParsingException`` at import time, which is what we are fixing
here.
"""

from typing import Any, Dict, List, Optional

from tools_augmented import (
    get_financial_items_for_category,
    extract_metric,
    calculate_percentage_change,
    round_to_half_percent,
    format_percentage,
    # Distractors / auxiliary helpers
    list_transactions_above,
    get_policy_exposure,
)

# ---------------------------------------------------------------------------
# smolagents decorator (imported lazily to avoid issues in non-eval envs)
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # noqa: N811 keep naming parity
except ImportError as exc:  # pragma: no cover – provided in evaluation image
    raise ImportError(
        "The 'smolagents' package is required to use these tool wrappers. "
        "Install it via `pip install smolagents`."
    ) from exc

###############################################################################
#                                MAIN TOOLS                                   #
###############################################################################

@_make_tool
def get_financial_items_for_category_tool(year: int, category: str) -> Dict[str, float]:
    """Return all financial line-items for the requested year & category.

    Args:
        year: Calendar year (e.g. ``2012``).
        category: Business category such as ``"A&E"``, ``"Life"`` etc.

    Returns:
        A mapping ``{line_item_name: value_in_millions}``.
    """
    return get_financial_items_for_category(year, category)


@_make_tool
def extract_metric_tool(line_items: Dict[str, float], metric_name: str) -> float:
    """Extract a single metric from a dictionary of line-items.

    Args:
        line_items: Dictionary produced by
            :pyfunc:`get_financial_items_for_category_tool`.
        metric_name: Key to pull from *line_items* (e.g. ``"net_reserves"``).

    Returns:
        Numeric value associated with *metric_name*.
    """
    return extract_metric(line_items, metric_name)


@_make_tool
def calculate_percentage_change_tool(current: float, previous: float) -> float:
    """Compute the raw percentage change between two numbers.

    Args:
        current: Current-period numeric value.
        previous: Previous-period numeric value.

    Returns:
        Percentage change computed as ``((current - previous) / previous) * 100``.
    """
    return calculate_percentage_change(current, previous)


@_make_tool
def round_to_half_percent_tool(value: float) -> float:
    """Round a numeric percentage to the nearest 0.5 percentage point.

    Args:
        value: Percentage value (positive or negative).

    Returns:
        *value* rounded to the nearest 0.5 with one decimal place preserved.
    """
    return round_to_half_percent(value)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric percentage with one decimal place and a trailing "%".

    Args:
        value: Numeric percentage.

    Returns:
        Formatted string, e.g. ``"-11.5%"``.
    """
    return format_percentage(value)

###############################################################################
#                        DISTRACTOR / AUXILIARY TOOLS                         #
###############################################################################

@_make_tool
def list_transactions_above_tool(amount_threshold: float) -> List[Dict[str, Any]]:
    """List random transactions whose |amount| exceeds *amount_threshold*.

    Args:
        amount_threshold: Absolute USD value; a maximum of 25 rows are returned.

    Returns:
        A list of transaction dictionaries with keys
        ``id, tx_date, counterparty, amount_usd, description``.
    """
    return list_transactions_above(amount_threshold)


@_make_tool
def get_policy_exposure_tool(policy_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve exposure information for a single insurance policy.

    Args:
        policy_id: Primary-key identifier of the policy.

    Returns:
        Dictionary describing the policy, or ``None`` if not found.
    """
    return get_policy_exposure(policy_id)

###############################################################################
#                               TOOL REGISTRY                                 #
###############################################################################

TOOLS = [
    get_financial_items_for_category_tool,
    extract_metric_tool,
    calculate_percentage_change_tool,
    round_to_half_percent_tool,
    format_percentage_tool,
    # Distractors
    list_transactions_above_tool,
    get_policy_exposure_tool,
]
