from __future__ import annotations

"""Bridge layer that adapts the domain-specific helper functions in
``tools_augmented.py`` into *smolagents*-compatible Tool objects.

The script ``agent_runner.py`` imports this module and expects a module-level
variable named ``TOOLS`` containing **callable** tool objects.  Each of the
public helper functions that an LLM agent might need is wrapped below with the
``@_make_tool`` decorator so that *smolagents* can automatically expose the
function’s signature and docstring to the language model.
"""

from typing import Any, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_fiscal_year_id,
    get_segment_id,
    get_sales_millions,
    get_usd_rate,
    convert_to_usd,
    calculate_percentage,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:  # noqa: D401
    """Return the database identifier for a fiscal year.

    Args:
        year: Four-digit fiscal year (e.g., ``2006``).

    Returns:
        Integer primary-key ID used inside the database for *year*.
    """

    return get_fiscal_year_id(year)


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the database identifier for a reporting segment.

    Args:
        segment_name: Name of the reporting segment (case-insensitive),
            e.g., ``"food and ingredients"``.

    Returns:
        Integer primary-key ID for the given segment.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_sales_millions_tool(  # noqa: D401
    fiscal_year_id: int,
    segment_id: int,
) -> Dict[str, Any]:
    """Return the net-sales amount and its stored currency.

    Args:
        fiscal_year_id: Value obtained from ``get_fiscal_year_id_tool``.
        segment_id: Value obtained from ``get_segment_id_tool``.

    Returns:
        A dictionary ``{"amount_millions": float, "currency_code": str}``.
    """

    amount, currency = get_sales_millions(fiscal_year_id, segment_id)
    return {"amount_millions": amount, "currency_code": currency}


@_make_tool
def get_usd_rate_tool(currency_code: str) -> float:  # noqa: D401
    """Return the FX rate that converts *currency_code* into USD.

    Args:
        currency_code: ISO currency code (e.g., ``"EUR"``).

    Returns:
        The multiplicative factor which, when applied to an amount denominated
        in *currency_code*, yields the value in U.S. dollars.
    """

    return get_usd_rate(currency_code)


@_make_tool
def convert_to_usd_tool(amount_millions: float, currency_code: str) -> float:  # noqa: D401
    """Convert a sales amount from its currency into USD-millions.

    Args:
        amount_millions: Sales amount in millions expressed in *currency_code*.
        currency_code: ISO currency code matching the amount (e.g., ``"JPY"``).

    Returns:
        The sales amount re-expressed in millions of U.S. dollars.
    """

    return convert_to_usd(amount_millions, currency_code)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> str:  # noqa: D401
    """Return *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value.

    Returns:
        A string such as ``"28%"`` rounded to the nearest whole percent.
    """

    return calculate_percentage(part, whole)

###############################################################################
# Public list of tools consumed by ``agent_runner.py``                        #
###############################################################################

TOOLS = [
    get_fiscal_year_id_tool,
    get_segment_id_tool,
    get_sales_millions_tool,
    get_usd_rate_tool,
    convert_to_usd_tool,
    calculate_percentage_tool,
]
