from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented.py`` as *smolagents*
`Tool` objects so that *agent_runner.py* can plug them into a
``ToolCallingAgent``.  Every wrapper **must have a fully-specified docstring**
with an "Args" (and, where relevant, "Returns") section – this is mandatory
because the smolagents library parses the docstrings to build the JSON schema
used for tool calling.  Missing argument descriptions will raise a
``DocstringParsingException`` (which is exactly the traceback we just saw).
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_acquisitions_by_keyword,
    get_share_issuances_for_acquisition,
    get_specific_share_issuance,
    convert_thousands_to_dollars,
    convert_currency,
    round_to_single_decimal,
)

###############################################################################
# Core tools – these are the minimal set required to solve the task
###############################################################################


@_make_tool
def search_acquisitions_by_keyword_tool(keyword: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Return acquisitions whose *name* contains the provided **keyword**.

    Args:
        keyword: Case-insensitive substring to match inside each acquisition
            name (e.g. ``"AEG"``).

    Returns:
        A list where each element is a ``dict`` with keys::

            id              – primary-key of the acquisition (int)
            name            – full acquisition name (str)
            announce_date   – ISO date string of announcement (str)
            target_country  – country of the target (str)
            industry        – target's industry (str)
    """

    return search_acquisitions_by_keyword(keyword)


@_make_tool
def get_share_issuances_for_acquisition_tool(acquisition_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """List *all* share-issuance rows tied to a particular acquisition.

    Args:
        acquisition_id: Numeric **id** of the acquisition returned by
            ``search_acquisitions_by_keyword_tool``.

    Returns:
        A list of ``dict`` objects.  Each dictionary contains::

            share_class            – share class name (str)
            shares_issued          – number of shares issued (int)
            fair_value_thousands   – aggregate fair value, *in thousands* (float)
            currency               – ISO currency code of the value (str)
    """

    return get_share_issuances_for_acquisition(acquisition_id)


@_make_tool
def get_specific_share_issuance_tool(acquisition_id: int, share_class: str) -> Dict[str, Any]:  # noqa: D401,E501
    """Fetch the issuance record for a given **share_class** within an acquisition.

    Args:
        acquisition_id: Primary-key of the acquisition that contains the share
            issuance.
        share_class: Exact (case-insensitive) name of the share class to pull
            (e.g. ``"Hologic common"``).

    Returns:
        A single ``dict`` with keys::

            shares_issued          – number of shares issued (int)
            fair_value_thousands   – aggregate fair value, *in thousands* (float)
            currency               – ISO currency code of the value (str)
    """

    return get_specific_share_issuance(acquisition_id, share_class)


@_make_tool
def convert_thousands_to_dollars_tool(amount_thousands: float) -> float:  # noqa: D401
    """Convert a figure expressed in *thousands* of currency units to plain units.

    Args:
        amount_thousands: Numeric amount that is currently expressed in
            **thousands**.  Passing ``5.3`` corresponds to 5.3 *thousand* (i.e.
            5,300).

    Returns:
        The same number scaled to full currency units (e.g. ``5300.0``).
    """

    return convert_thousands_to_dollars(amount_thousands)


@_make_tool
def convert_currency_tool(amount: float, from_currency: str, to_currency: str = "USD") -> float:  # noqa: D401,E501
    """Convert *amount* from **from_currency** into **to_currency**.

    Args:
        amount: The numeric amount to convert.
        from_currency: ISO currency code representing the currency that
            *amount* is currently denominated in.
        to_currency: Desired ISO currency code (defaults to ``"USD"``).  Only
            conversions *into* USD are supported by the underlying dataset.

    Returns:
        The converted amount expressed in the target currency.
    """

    return convert_currency(amount, from_currency, to_currency)


@_make_tool
def round_to_single_decimal_tool(value: float) -> float:  # noqa: D401
    """Round *value* to one decimal place (0.1 precision).

    Args:
        value: Numeric value that needs rounding.

    Returns:
        The rounded number with exactly one digit after the decimal point.
    """

    return round_to_single_decimal(value)


###############################################################################
# Registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    search_acquisitions_by_keyword_tool,
    get_share_issuances_for_acquisition_tool,
    get_specific_share_issuance_tool,
    convert_thousands_to_dollars_tool,
    convert_currency_tool,
    round_to_single_decimal_tool,
]