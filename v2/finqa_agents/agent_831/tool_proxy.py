"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the augmented finance-database helpers as *smolagents* tools so that
`agent_runner.py` can import them via the TOOLS list.

Each helper from tools_augmented.py is wrapped with the @_make_tool decorator
to generate the JSON schema that smolagents needs for function-calling.
"""

from __future__ import annotations

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_all_obligation_type_names,
    get_obligation_type_id,
    get_period_amount,
    list_all_period_labels,
    sum_all_non_total_periods,
    get_company_meta,
    get_random_exchange_rate,
)

###############################################################################
# Core task-relevant tools
###############################################################################


@_make_tool
def list_all_obligation_type_names_tool() -> List[str]:
    """Return all obligation type names stored in the synthetic DB.

    Returns:
        List[str]: Alphabetically-sorted obligation names such as
            ``["capital leases", "operating leases", …]``.
    """

    return list_all_obligation_type_names()


@_make_tool
def get_obligation_type_id_tool(obligation_name: str) -> Optional[int]:
    """Map an obligation *name* (case-insensitive) to its numeric primary key.

    Args:
        obligation_name (str): Human-readable label, e.g. ``"purchase obligations"``.

    Returns:
        Optional[int]: Internal identifier or ``None`` if the name is unknown.
    """

    return get_obligation_type_id(obligation_name)


@_make_tool
def get_period_amount_tool(obligation_id: int, period_label: str) -> Optional[int]:
    """Fetch the USD amount for a given obligation-period pair.

    Args:
        obligation_id (int): ID obtained from ``get_obligation_type_id_tool``.
        period_label (str): One of ``"total"``, ``"<1yr"``, ``"1-3yr"``,
            ``"3-5yr"`` or ``">5yr"`` (case-insensitive).

    Returns:
        Optional[int]: Amount in whole US dollars, or ``None`` if absent.
    """

    return get_period_amount(obligation_id, period_label)


@_make_tool
def list_all_period_labels_tool() -> List[str]:
    """Return the list of distinct period labels present in the DB.

    Returns:
        List[str]: Something like ``["<1yr", "1-3yr", "3-5yr", ">5yr", "total"]``.
    """

    return list_all_period_labels()


@_make_tool
def sum_all_non_total_periods_tool(obligation_id: int) -> int:
    """Aggregate the amounts across all sub-periods (excludes the *total* row).

    Args:
        obligation_id (int): Primary-key of an obligation type.

    Returns:
        int: Sum of ``"<1yr"``, ``"1-3yr"``, ``"3-5yr"`` and ``">5yr"`` rows.
    """

    return sum_all_non_total_periods(obligation_id)

###############################################################################
# Supplementary / distraction tools (not required for the optimal chain)
###############################################################################


@_make_tool
def get_company_meta_tool(key: str) -> Optional[str]:
    """Retrieve miscellaneous company metadata (mostly irrelevant).

    Args:
        key (str): Metadata key, e.g. ``"company_name"``.

    Returns:
        Optional[str]: Stored value or ``None`` when the key is missing.
    """

    return get_company_meta(key)


@_make_tool
def get_random_exchange_rate_tool(
    base_currency: str = "USD", quote_currency: str = "EUR"
) -> float:
    """Return a synthetic FX rate – purely decorative / distractor.

    Args:
        base_currency (str, optional): ISO code of the base currency. Defaults to "USD".
        quote_currency (str, optional): ISO code of the quote currency. Defaults to "EUR".

    Returns:
        float: Randomly generated exchange rate rounded to 4 decimals.
    """

    return get_random_exchange_rate(base_currency, quote_currency)

###############################################################################
# The list that agent_runner.py expects to import
###############################################################################

TOOLS = [
    list_all_obligation_type_names_tool,
    get_obligation_type_id_tool,
    get_period_amount_tool,
    list_all_period_labels_tool,
    sum_all_non_total_periods_tool,
    get_company_meta_tool,
    get_random_exchange_rate_tool,
]
