from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the business-domain helper functions located in *tools_augmented.py*
as smolagents-compatible tools.  The agent_runner.py script simply imports
`TOOLS` from this module and passes them to a `ToolCallingAgent`.

Every wrapper function is decorated with `@_make_tool` so that smolagents
can automatically derive the JSON-schema interface and make the tool
callable from an LLM.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_long_term_periods,
    map_period_label_to_code,
    get_long_term_commitment_amount,
    get_commitments_total,
    get_yearly_commitment,
    list_vendor_names,
    get_fx_rate,
)

###############################################################################
# Core tools – required to compute the final answer
###############################################################################


@_make_tool
def list_long_term_periods_tool() -> List[str]:
    """Return all human-readable labels that identify long-term commitment buckets.

    Returns:
        A list of strings such as ``["thereafter", "beyond_2030", ...]``.
    """

    return list_long_term_periods()


@_make_tool
def map_period_label_to_code_tool(label: str) -> str:
    """Translate a human-readable period label (e.g. ``"thereafter"``) to its internal code.

    Args:
        label: The human-readable label that appears in the SEC table.

    Returns:
        The internal ``period_code`` string used by the database (e.g. ``"LT1"``).
    """

    return map_period_label_to_code(label)


@_make_tool
def get_long_term_commitment_amount_tool(period_code: str) -> float:
    """Return the purchase-commitment amount linked to a long-term bucket.

    Args:
        period_code: Output of :pyfunc:`map_period_label_to_code_tool` (e.g. ``"LT1"``).

    Returns:
        Commitment amount expressed in **millions** of U.S. dollars.
    """

    return get_long_term_commitment_amount(period_code)


@_make_tool
def get_commitments_total_tool(category: str = "enforceable_total") -> float:
    """Return the grand total of enforceable purchase commitments.

    Args:
        category: Disclosure category for which the total is requested.  The default
            ``"enforceable_total"`` matches the grand total shown in the filing.

    Returns:
        Total amount in **millions** of U.S. dollars.
    """

    return get_commitments_total(category)


###############################################################################
# Supplementary / noise tools – included in the system prompt for realism
###############################################################################


@_make_tool
def get_yearly_commitment_tool(year: int) -> float:
    """Return the commitment amount allocated to a specific fiscal year (2016-2020).

    Args:
        year: Four-digit fiscal year (e.g., ``2018``).

    Returns:
        Commitment amount in millions of U.S. dollars.
    """

    return get_yearly_commitment(year)


@_make_tool
def list_vendor_names_tool() -> List[str]:
    """List the names of all vendors contained in the database (noise tool).

    Returns:
        A list with vendor names.
    """

    return list_vendor_names()


@_make_tool
def get_fx_rate_tool(date: str, currency: str) -> float:
    """Retrieve a historical FX rate (noise tool).

    Args:
        date: Calendar date in ISO ``YYYY-MM-DD`` format (e.g., ``"2015-06-30"``).
        currency: ISO 3-letter currency code (e.g., ``"EUR"``).

    Returns:
        The FX rate as a floating-point number.
    """

    return get_fx_rate(date, currency)


###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_long_term_periods_tool,
    map_period_label_to_code_tool,
    get_long_term_commitment_amount_tool,
    get_commitments_total_tool,
    get_yearly_commitment_tool,
    list_vendor_names_tool,
    get_fx_rate_tool,
]
