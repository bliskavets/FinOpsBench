from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the exact same helper functions found in ``tools_augmented.py`` but
wrapped with HuggingFace *smolagents* ``@tool`` decorator so the
``ToolCallingAgent`` in *agent_runner.py* can discover and invoke them.

The only purpose of this file is to register those helpers and **document**
their signatures in a way that *smolagents* can auto-generate the JSON schema
required for tool calling.  Each argument therefore **must** be explicitly
mentioned in the docstring under an "Args:" section; otherwise the library
throws a ``DocstringParsingException``.
"""

from typing import Any, Dict, List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_years_with_official_maturity_data,
    get_official_maturity_amount,
    list_debt_instruments_maturing_in_year,
    get_instrument_maturity_amount,
    get_instrument_overview,
    get_raw_total_maturity_amount,
    get_total_coupon_payments_for_year,
)

###############################################################################
# Public tool wrappers – *all* arguments documented to satisfy smolagents     #
###############################################################################


@_make_tool
def list_years_with_official_maturity_data_tool() -> List[int]:
    """Return the fiscal years covered by management's official maturity table.

    Returns:
        A **sorted** list of fiscal years, e.g. ``[2018, 2019, 2020, 2021]``.
    """

    return list_years_with_official_maturity_data()


@_make_tool
def get_official_maturity_amount_tool(year: int) -> float:  # noqa: D401
    """Return the *official* long-term-debt maturity amount for a given year.

    Args:
        year: Fiscal year of interest (e.g. ``2021``).

    Returns:
        Aggregate amount scheduled to mature in *year* (USD **millions**).
    """

    return get_official_maturity_amount(year)


@_make_tool
def list_debt_instruments_maturing_in_year_tool(year: int) -> List[Tuple[int, str]]:
    """List the individual debt instruments whose principal comes due in a year.

    Args:
        year: Fiscal year to inspect (e.g. ``2022``).

    Returns:
        A list of tuples ``(debt_id, instrument_name)`` identifying each
        instrument maturing in the specified year.
    """

    return list_debt_instruments_maturing_in_year(year)


@_make_tool
def get_instrument_maturity_amount_tool(debt_id: int) -> float:
    """Return the amount repaid by a single debt instrument at maturity.

    Args:
        debt_id: Internal identifier of the debt instrument as returned by
            ``list_debt_instruments_maturing_in_year_tool``.

    Returns:
        Principal amount (USD **millions**) scheduled to be repaid at maturity.
    """

    return get_instrument_maturity_amount(debt_id)


@_make_tool
def get_instrument_overview_tool(debt_id: int) -> Dict[str, Any]:
    """Provide descriptive metadata about a debt instrument.

    Args:
        debt_id: Internal identifier of the debt instrument.

    Returns:
        Dictionary containing keys like ``instrument_name``, ``coupon_rate``,
        ``issue_year`` and ``maturity_year``.
    """

    return get_instrument_overview(debt_id)


@_make_tool
def get_raw_total_maturity_amount_tool(year: int) -> float:
    """Return the **raw** (unadjusted) total of maturities scheduled for a year.

    Args:
        year: Fiscal year of interest (e.g. ``2021``).

    Returns:
        Sum of principal amounts (USD **millions**) scheduled to mature in the
        specified year *without* management's disclosure adjustments.
    """

    return get_raw_total_maturity_amount(year)


@_make_tool
def get_total_coupon_payments_for_year_tool(year: int) -> float:
    """Return the total coupon payments expected during a calendar year.

    Note: This is a *distractor* tool – not needed to answer the core
    question but exposed to resemble a realistic, noisy environment.

    Args:
        year: Calendar year (e.g. ``2023``).

    Returns:
        Aggregate coupon cash payments for the specified year (USD **millions**).
    """

    return get_total_coupon_payments_for_year(year)


###############################################################################
# Registry consumed by agent_runner.py                                        #
###############################################################################

TOOLS = [
    list_years_with_official_maturity_data_tool,
    get_official_maturity_amount_tool,
    list_debt_instruments_maturing_in_year_tool,
    get_instrument_maturity_amount_tool,
    get_instrument_overview_tool,
    get_raw_total_maturity_amount_tool,
    get_total_coupon_payments_for_year_tool,
]
