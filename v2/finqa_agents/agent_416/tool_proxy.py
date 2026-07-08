from __future__ import annotations

"""tool_proxy.py
------------------
Expose the domain-specific callables from *tools_augmented.py* as
`smolagents`-compatible tools so that `agent_runner.py` can import the
`TOOLS` list and build a functioning `ToolCallingAgent`.

The only change versus the earlier, failing version is that **all** docstrings
now contain an explicit description for *every* parameter.  The *smolagents*
JSON-schema generator is strict – omitting any argument description raises a
`DocstringParsingException`.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_maturity_categories,
    list_year_labels_in_category,
    get_year_sequence_index,
    get_debt_maturity_amount,
    list_all_instruments,          # noise / distraction
    get_instrument_interest_rate,  # noise / distraction
    sample_hedging_contracts,      # noise / distraction
)

###############################################################################
# Core tools – needed to solve the target question                            #
###############################################################################

@_make_tool
def list_maturity_categories_tool() -> List[str]:
    """Return textual names of maturity-schedule categories.

    Returns:
        A list containing category names such as ``["scheduled", "aggregate"]``.
    """

    return list_maturity_categories()


@_make_tool
def list_year_labels_in_category_tool(category_name: str) -> List[str]:
    """Return chronologically ordered year labels for the given category.

    Args:
        category_name: Name of a maturity-schedule category (for example,
            ``"scheduled"``).

    Returns:
        An ordered list of year labels, e.g. ``["2008", "2009", "2010"]``.
    """

    return list_year_labels_in_category(category_name)


@_make_tool
def get_year_sequence_index_tool(year_label: str) -> int:
    """Return the 1-based chronological index for a year label.

    Args:
        year_label: Calendar year label whose position is requested
            (for example, ``"2009"``).

    Returns:
        Integer sequence index where ``1`` corresponds to the earliest year
        bucket disclosed in the financial statement.
    """

    return get_year_sequence_index(year_label)


@_make_tool
def get_debt_maturity_amount_tool(year_label: str) -> int:
    """Return the scheduled cash payment (in thousands) for a year label.

    Args:
        year_label: Calendar year label, e.g. ``"2008"``.

    Returns:
        Scheduled payment amount expressed in *thousands* of USD.
    """

    return get_debt_maturity_amount(year_label)

###############################################################################
# Distraction / supplementary tools                                           #
###############################################################################

@_make_tool
def list_all_instruments_tool() -> List[str]:
    """List descriptive names of individual debt instruments (noise).

    Returns:
        A list of instrument names that exist in the synthetic database.
    """

    return list_all_instruments()


@_make_tool
def get_instrument_interest_rate_tool(instrument_name: str) -> float:
    """Return the coupon / interest rate for a named instrument (noise).

    Args:
        instrument_name: Exact descriptive instrument name as produced by
            :pyfunc:`list_all_instruments_tool`, for example
            ``"Senior Notes 5.00% 2025"``.

    Returns:
        The instrument's interest rate expressed as a floating-point percentage
        (e.g., ``5.25`` for 5.25%).
    """

    return get_instrument_interest_rate(instrument_name)


@_make_tool
def sample_hedging_contracts_tool(limit: int = 3) -> List[Dict[str, Any]]:
    """Return a random subset of hedging contracts (noise).

    Args:
        limit: Maximum number of contracts to return.  Must be a positive
            integer.  Defaults to ``3``.

    Returns:
        A list with at most *limit* dictionaries.  Each dictionary contains the
        keys ``contract_id``, ``counterparty``, ``notional`` and ``maturity``.
    """

    return sample_hedging_contracts(limit)

###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    # --- core tools -------------------------------------------------------
    list_maturity_categories_tool,
    list_year_labels_in_category_tool,
    get_year_sequence_index_tool,
    get_debt_maturity_amount_tool,
    # --- noise tools ------------------------------------------------------
    list_all_instruments_tool,
    get_instrument_interest_rate_tool,
    sample_hedging_contracts_tool,
]
