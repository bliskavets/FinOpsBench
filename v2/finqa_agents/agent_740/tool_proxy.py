from __future__ import annotations

"""tool_proxy.py
Expose the finance-domain helpers from *tools_augmented.py* as
smolagents-compatible tools that the agent_runner.py script can import.

Every helper is wrapped with the `@_make_tool` decorator coming from
`smolagents.tools`.  The decorated callables are subsequently collected in the
module-level list `TOOLS`, which `agent_runner.py` expects to find.

The only obstacle we previously encountered was that smolagents is strict about
function docstrings: **every argument appearing in the signature must also be
present and documented in the docstring**.  The earlier version of this file
was missing the per-argument descriptions for two decoy helpers, triggering a
`DocstringParsingException` at import time.

The docstrings below have therefore been expanded so that *each parameter is
explicitly documented*, fully satisfying smolagents’ JSON-schema generator.
"""

from typing import List, Union, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_child_segments,
    get_operating_income_by_segment,
    get_total_operating_income,
    calculate_percentage,
    convert_amount,
    get_exchange_rate,
)

###############################################################################
# Primary tool wrappers
###############################################################################


@_make_tool
def list_child_segments_tool(parent_segment: str) -> List[str]:
    """Return the direct child-segment names of *parent_segment*.

    Args:
        parent_segment: Name of the parent segment (case-insensitive, e.g.,
            "asia-pacific").

    Returns:
        A list containing the names of the parent’s immediate child segments.
        If the segment has no children an empty list is returned.
    """
    return list_child_segments(parent_segment)


@_make_tool
def get_operating_income_by_segment_tool(
    segment: str,
    year: int,
    currency: str = "USD",
) -> float:
    """Fetch operating income (in thousands) for *segment* and *year*.

    Args:
        segment:  Segment name (e.g., "asia-pacific").
        year:     Fiscal year (e.g., 2016).
        currency: Desired reporting currency.  If the stored currency differs,
                  the value is automatically FX-converted.

    Returns:
        Operating income expressed in *thousands* of the requested currency.
    """
    return get_operating_income_by_segment(segment, year, currency)


@_make_tool
def get_total_operating_income_tool(year: int, currency: str = "USD") -> float:
    """Return company-wide total operating income for *year*.

    Args:
        year:     Fiscal year (e.g., 2016).
        currency: Currency in which the result should be expressed.  Defaults
                  to "USD".

    Returns:
        Total operating income in *thousands* of the requested currency.
    """
    return get_total_operating_income(year, currency)


@_make_tool
def calculate_percentage_tool(
    part: float,
    whole: float,
    as_string: bool = True,
) -> Union[str, float]:
    """Convert two numbers into a percentage.

    Args:
        part:      Numerator value.
        whole:     Denominator value.
        as_string: When *True* (default) returns a rounded, human-readable
                    string such as "16%"; when *False* returns the raw float.

    Returns:
        The percentage representation of *part* divided by *whole* (either as a
        string or float, depending on *as_string*).
    """
    return calculate_percentage(part, whole, as_string)

###############################################################################
# Supplementary / distracting tools (not required for optimal reasoning)
###############################################################################


@_make_tool
def convert_amount_tool(
    amount: float,
    from_currency: str,
    to_currency: str,
    year: int,
) -> float:
    """Convert *amount* from one currency to another.

    Args:
        amount:         Monetary amount expressed in *from_currency*.
        from_currency:  ISO code of the currency in which *amount* is
                         currently denominated (e.g., "EUR").
        to_currency:    ISO code of the currency into which *amount* should be
                         converted (e.g., "USD").
        year:           Fiscal year that determines which FX rates are applied.

    Returns:
        The value of *amount* expressed in *to_currency* using the FX rate
        stored for *year*.
    """
    return convert_amount(amount, from_currency, to_currency, year)


@_make_tool
def get_exchange_rate_tool(year: int, currency: str) -> Optional[float]:
    """Retrieve the USD exchange-rate for *currency* in *year*.

    Args:
        year:     Fiscal year for which the exchange rate is requested
                   (e.g., 2016).
        currency: ISO currency code to look up (e.g., "BRL").

    Returns:
        The number of USD equivalent to one unit of *currency* in *year*.
        Returns ``None`` if the rate is absent from the database.
    """
    return get_exchange_rate(year, currency)

###############################################################################
# Registry expected by agent_runner.py
###############################################################################

TOOLS = [
    list_child_segments_tool,
    get_operating_income_by_segment_tool,
    get_total_operating_income_tool,
    calculate_percentage_tool,
    convert_amount_tool,  # decoy
    get_exchange_rate_tool,  # decoy
]
