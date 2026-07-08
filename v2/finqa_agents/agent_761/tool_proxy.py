from __future__ import annotations

"""tool_proxy.py
=================
Expose the business-logic helpers in *tools_augmented.py* as **smolagents**
compatible tools.  Each wrapper is decorated with ``@_make_tool`` so that the
package can auto-generate the JSON schema it needs when the agent is running
inside *agent_runner.py*.

IMPORTANT:  smolagents **requires** that every argument appearing in the
function signature be documented in the docstring under an ``Args:`` (Google
style) section, otherwise JSON-schema generation fails.  The previous version
omitted those details for some wrappers which triggered a
`DocstringParsingException`.  This revision adds complete, explicit docstrings
for all parameters and return values.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helper functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_tax_related_captions,
    is_caption_tax_related,
    get_amount_for_caption,
    get_amounts_for_captions,
    get_prepaid_and_other_current_assets_total,
    get_overall_current_assets_total,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Wrapper layer – register each helper as a smolagents Tool
# ---------------------------------------------------------------------------


@_make_tool
def get_tax_related_captions_tool() -> List[str]:
    """Return a list of captions that the company considers tax-related.

    Returns:
        List[str]: A list such as
            ``["prepaid income tax", "value added tax and other consumption tax receivables"]``.
    """

    return get_tax_related_captions()


@_make_tool
def is_caption_tax_related_tool(caption: str) -> bool:
    """Tell whether *caption* is tax-related.

    Args:
        caption (str): The line-item caption to check – e.g. ``"prepaid income tax"``.

    Returns:
        bool: ``True`` if *caption* is flagged as tax-related, else ``False``.
    """

    return is_caption_tax_related(caption)


@_make_tool
def get_amount_for_caption_tool(year: int, caption: str) -> int:
    """Return the monetary amount (in thousands of USD) for *caption* in *year*.

    Args:
        year (int): Fiscal year (e.g., ``2011``).
        caption (str): Line-item caption whose amount is requested.

    Returns:
        int: Amount expressed in **thousands of U.S. dollars**.
    """

    return get_amount_for_caption(year, caption)


@_make_tool
def get_amounts_for_captions_tool(year: int, captions: List[str]) -> Dict[str, int]:
    """Return a mapping from each caption to its amount for *year*.

    Args:
        year (int): Fiscal year (e.g., ``2011``).
        captions (List[str]): Collection of captions to retrieve.

    Returns:
        Dict[str, int]: ``{caption: amount_kusd}``, where every amount is in
        thousands of U.S. dollars.
    """

    return get_amounts_for_captions(year, captions)


@_make_tool
def get_prepaid_and_other_current_assets_total_tool(year: int) -> int:
    """Return the subtotal labelled “prepaid and other current assets” for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        int: Subtotal in thousands of U.S. dollars.
    """

    return get_prepaid_and_other_current_assets_total(year)


@_make_tool
def get_overall_current_assets_total_tool(year: int) -> int:
    """Return the broader subtotal “current assets total” for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        int: Overall current-assets subtotal in thousands of USD.
    """

    return get_overall_current_assets_total(year)


@_make_tool
def calculate_percentage_tool(numerator: int, denominator: int) -> str:
    """Return the rounded percentage ``numerator / denominator``.

    Args:
        numerator (int): Numerator of the fraction.
        denominator (int): Denominator (must be non-zero).

    Returns:
        str: Percentage rendered as a human-readable string, e.g. ``"45%"``.
    """

    return calculate_percentage(numerator, denominator)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_tax_related_captions_tool,
    is_caption_tax_related_tool,
    get_amount_for_caption_tool,
    get_amounts_for_captions_tool,
    get_prepaid_and_other_current_assets_total_tool,
    get_overall_current_assets_total_tool,
    calculate_percentage_tool,
]
