from __future__ import annotations

"""Tool-proxy layer that adapts the helper functions in *tools_augmented.py*
so that they are compatible with HuggingFace’s *smolagents* package.

The file exposes:
    • A thin, @tool-decorated wrapper around every helper function.
    • A single public variable `TOOLS` – a list containing **all** wrapped
      functions.  The runner script (agent_runner.py) imports this list and
      feeds it to the LLM agent.

Nothing in this proxy adds business logic; it merely fulfils the interface
contract expected by the evaluation harness.
"""

from typing import List, Dict, Tuple, Union, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the domain-specific helper implementations
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_by_acquirer,
    list_line_items_for_acquisition,
    get_amount_for_item,
    compute_percentage,
    get_total_purchase_price,
)

###############################################################################
# Wrapper functions – each decorated with @_make_tool so that *smolagents*
# recognises them as callable tools.
###############################################################################


@_make_tool
def list_acquisitions_by_acquirer_tool(acquirer: str) -> List[Dict[str, Union[int, str, float]]]:
    """Return all acquisitions where the *acquirer* name matches.

    Args:
        acquirer: Company name to search for (case-insensitive).

    Returns:
        A list of dictionaries.  Each dict contains the keys
        ``id, acquirer, target, announcement_year, total_price``.
    """
    return list_acquisitions_by_acquirer(acquirer)


@_make_tool
def list_line_items_for_acquisition_tool(acquisition_id: int) -> List[Tuple[str, float]]:
    """Return the purchase-price allocation for the specified acquisition.

    Args:
        acquisition_id: Primary-key ID of the acquisition returned by
            *list_acquisitions_by_acquirer_tool*.

    Returns:
        A list of ``(item, amount)`` tuples where *amount* is in millions USD.
    """
    return list_line_items_for_acquisition(acquisition_id)


@_make_tool
def get_amount_for_item_tool(acquisition_id: int, item_name: str) -> Optional[float]:
    """Return the numeric amount for a single line-item.

    Args:
        acquisition_id: Primary-key ID of the acquisition of interest.
        item_name: Exact label of the line-item (e.g., "goodwill"). Case-insensitive.

    Returns:
        The amount in millions USD, or ``None`` if the item is missing.
    """
    return get_amount_for_item(acquisition_id, item_name)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 0) -> str:
    """Compute *part / whole* and format as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        decimals: Number of decimal places to include (default: 0).

    Returns:
        A formatted percentage string such as "71%" or "71.4%".
    """
    return compute_percentage(part, whole, decimals)


@_make_tool
def get_total_purchase_price_tool(acquisition_id: int) -> Optional[float]:
    """Return the headline purchase consideration for an acquisition.

    Args:
        acquisition_id: Primary-key ID of the acquisition.

    Returns:
        The total purchase price in millions USD, or ``None`` if not found.
    """
    return get_total_purchase_price(acquisition_id)


# ---------------------------------------------------------------------------
# Public tool list expected by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_acquisitions_by_acquirer_tool,
    list_line_items_for_acquisition_tool,
    get_amount_for_item_tool,
    compute_percentage_tool,
    get_total_purchase_price_tool,
]
