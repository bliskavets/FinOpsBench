from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers from *tools_augmented.py* as
`smolagents`-compatible tools.  Each helper is wrapped with the
`@_make_tool` decorator so that the `agent_runner.py` script can simply do

    from tool_proxy import TOOLS

and obtain a ready-to-use list of Tool objects.

The ONLY purpose of this module is to adapt function signatures +
docstrings to the strict schema-generation requirements of *smolagents*.
No business logic is implemented here.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw helpers from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_obligation_names,
    find_obligation_id_by_name,
    find_timeframe_id_by_label,
    list_supported_currency_codes,
    get_amount_mn_for_obligation_timeframe,
    convert_to_usd,
)

# ---------------------------------------------------------------------------
# Wrap helpers into SmolAgents *tools* with fully-specified docstrings.
# The library requires every parameter to be documented under an "Args:" or
# "Parameters" section – otherwise JSON-schema generation fails.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_obligation_names_tool() -> List[str]:
    """Return the exact names of every obligation stored in the DB.

    Returns:
        List[str]: A list such as ``["long-term debt", "operating leases", ...]``.
    """

    return list_all_obligation_names()


@_make_tool
def find_obligation_id_by_name_tool(name: str) -> int:
    """Resolve an obligation *name* to its primary-key identifier.

    Args:
        name (str): The obligation name **exactly** as stored in the database
            (case-insensitive).

    Returns:
        int: The numeric `id` corresponding to the supplied obligation name.
    """

    return find_obligation_id_by_name(name)


@_make_tool
def find_timeframe_id_by_label_tool(label: str) -> int:
    """Return the identifier of a timeframe bucket.

    Args:
        label (str): The textual timeframe label, for example ``"2013-2014"``
            or ``"total"``.

    Returns:
        int: The numeric `id` of the timeframe.
    """

    return find_timeframe_id_by_label(label)


@_make_tool
def list_supported_currency_codes_tool() -> List[str]:
    """List all ISO currency codes present in the synthetic dataset.

    Returns:
        List[str]: For example ``["EUR", "USD"]``.
    """

    return list_supported_currency_codes()


@_make_tool
def get_amount_mn_for_obligation_timeframe_tool(
    obligation_id: int,
    timeframe_id: int,
    currency_code: str = "USD",
) -> float:
    """Fetch the contractual amount that corresponds to the supplied keys.

    Args:
        obligation_id (int): Primary-key id of the obligation (see
            ``find_obligation_id_by_name``).
        timeframe_id (int): Primary-key id of the timeframe (see
            ``find_timeframe_id_by_label``).
        currency_code (str, optional): ISO currency code in which the amount
            should be returned. Defaults to ``"USD"``.

    Returns:
        float: The monetary amount expressed in *millions* of the requested
            currency.
    """

    return get_amount_mn_for_obligation_timeframe(obligation_id, timeframe_id, currency_code)


@_make_tool
def convert_to_usd_tool(amount: float, currency_code: str) -> float:
    """Convert a monetary amount into its USD equivalent.

    Args:
        amount (float): The value to convert.
        currency_code (str): The ISO currency code in which ``amount`` is
            denominated.

    Returns:
        float: The USD-converted value, rounded to six decimals.
    """

    return convert_to_usd(amount, currency_code)


# ---------------------------------------------------------------------------
# Public catalogue of all tools – order matters only for cosmetic reasons.
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_obligation_names_tool,
    find_obligation_id_by_name_tool,
    find_timeframe_id_by_label_tool,
    list_supported_currency_codes_tool,
    get_amount_mn_for_obligation_timeframe_tool,
    convert_to_usd_tool,
]
