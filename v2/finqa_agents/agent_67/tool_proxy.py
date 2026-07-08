from __future__ import annotations

"""tool_proxy.py – Adapts the raw helpers in *tools_augmented.py* into
smolagents-compatible callable tools.

All wrappers are decorated with ``@_make_tool`` so that *smolagents* can
inspect each function’s docstring and build an appropriate JSON schema for
function-calling chat models.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# Import the *actual* implementation logic from the augmented toolset
from tools_augmented import (
    list_obligation_types as _list_obligation_types,
    get_obligation_id as _get_obligation_id,
    list_period_codes as _list_period_codes,
    get_payment_amount as _get_payment_amount,
    compute_sum as _compute_sum,
    compute_percentage as _compute_percentage,
    get_facility_locations as _get_facility_locations,
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_obligation_types() -> List[str]:
    """Return all contractual-obligation names stored in the database."""

    return _list_obligation_types()


@_make_tool
def get_obligation_id(obligation_name: str) -> Optional[int]:
    """Translate a human-readable obligation name to its internal identifier.

    Args:
        obligation_name (str): The descriptive label (e.g. "operating leases").

    Returns:
        Optional[int]: Surrogate key used inside the database, or ``None`` if
            the name is not recognised.
    """

    return _get_obligation_id(obligation_name)


@_make_tool
def list_period_codes() -> List[str]:
    """Retrieve canonical time-bucket codes (e.g. "less_than_1_year")."""

    return _list_period_codes()


@_make_tool
def get_payment_amount(obligation_id: int, period_code: str) -> Optional[int]:
    """Fetch the monetary amount scheduled for an obligation / time bucket.

    Args:
        obligation_id (int): Internal id obtained from ``get_obligation_id``.
        period_code (str): One of the values returned by ``list_period_codes``.

    Returns:
        Optional[int]: Amount in *thousands* of USD, or ``None`` if no record
            exists for the specified parameters.
    """

    return _get_payment_amount(obligation_id, period_code)


@_make_tool
def compute_sum(values: List[int]) -> int:
    """Return the arithmetic **sum** of a list of integers.

    Args:
        values (List[int]): Sequence of integers to add together.

    Returns:
        int: The numerical sum of all items in *values*.
    """

    return _compute_sum(values)


@_make_tool
def compute_percentage(numerator: int, denominator: int, round_to: int = 0) -> str:
    """Compute ``numerator / denominator`` as a percentage string.

    Args:
        numerator (int): The part value.
        denominator (int): The whole value with which *numerator* is compared.
        round_to (int, optional): Decimal places to round to (default 0).

    Returns:
        str: Percentage formatted with a trailing percent sign (e.g. "14%").
    """

    return _compute_percentage(numerator, denominator, round_to)


@_make_tool
def get_facility_locations(country: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve information about facilities (provided as a decoy).

    Args:
        country (str, optional): If provided, filter results by country name.

    Returns:
        List[Dict[str, Any]]: Each item contains ``facility_name``, ``country``
            and ``square_feet`` fields.
    """

    return _get_facility_locations(country)


###############################################################################
# Public export expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_obligation_types,
    get_obligation_id,
    list_period_codes,
    get_payment_amount,
    compute_sum,
    compute_percentage,
    get_facility_locations,  # decoy tool – adds noise
]
