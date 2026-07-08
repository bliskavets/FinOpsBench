from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper that exposes the domain-specific helpers from
``tools_augmented.py`` as *smolagents*-compatible tools.  The agent_runner.py
file simply imports ``TOOLS`` from here and passes them straight to
``ToolCallingAgent``.

Each helper is wrapped with the ``@smolagents.tools.tool`` decorator (imported
here as ``_make_tool``) so that *smolagents* can auto-generate the JSON schema
and call them during a reasoning run.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_batch_codes_by_type_and_date,
    get_share_awards_thousands,
    get_fair_value_as_of,
    convert_thousands_to_shares,
    multiply,
    dollars_to_millions,
    # Optional / distraction helpers
    list_all_award_types,
    get_latest_fair_value,
)

# ─────────────────────────────── Core wrappers ────────────────────────────────


@_make_tool
def find_batch_codes_by_type_and_date_tool(award_type_label: str, iso_date: str) -> List[str]:
    """Locate batch codes matching both an award type and a reference date.

    Args:
        award_type_label: Award-type label such as "non-vested", "granted", etc.
        iso_date: Date in ISO-8601 format (YYYY-MM-DD).

    Returns:
        A list of batch-code strings that satisfy the criteria.
    """

    return find_batch_codes_by_type_and_date(award_type_label, iso_date)


@_make_tool
def get_share_awards_thousands_tool(batch_code: str) -> int:
    """Return the share-award figure, in **thousands**, for a batch.

    Args:
        batch_code: Canonical identifier of the stock-award batch.

    Returns:
        Number of share awards (in thousands).
    """

    return get_share_awards_thousands(batch_code)


@_make_tool
def get_fair_value_as_of_tool(batch_code: str, as_of_date: str) -> float:
    """Fetch the weighted-average grant-date fair value per share.

    Args:
        batch_code: Identifier of the stock-award batch.
        as_of_date: Exact date (YYYY-MM-DD) for which the fair value is needed.

    Returns:
        Fair value per share in U.S. dollars.
    """

    return get_fair_value_as_of(batch_code, as_of_date)


@_make_tool
def convert_thousands_to_shares_tool(value_in_thousands: int) -> int:
    """Convert a value expressed in thousands into absolute shares.

    Args:
        value_in_thousands: Quantity in thousands (e.g., 762).

    Returns:
        Absolute number of shares (e.g., 762_000).
    """

    return convert_thousands_to_shares(value_in_thousands)


@_make_tool
def multiply_tool(shares: int, price_per_share: float) -> float:
    """Multiply share count by price-per-share to obtain total dollars.

    Args:
        shares: Absolute number of shares.
        price_per_share: Fair value per share in USD.

    Returns:
        Total value in U.S. dollars.
    """

    return multiply(shares, price_per_share)


@_make_tool
def dollars_to_millions_tool(dollar_amount: float) -> float:
    """Convert dollars to millions, rounded to one decimal place.

    Args:
        dollar_amount: Dollar figure to convert.

    Returns:
        Equivalent amount expressed in millions of dollars.
    """

    return dollars_to_millions(dollar_amount)

# ────────────────────────────── Extra wrappers ────────────────────────────────


@_make_tool
def list_all_award_types_tool() -> List[str]:
    """Return every distinct award-type label present in the database.

    Returns:
        Alphabetically-sorted list of award-type labels.
    """

    return list_all_award_types()


@_make_tool
def get_latest_fair_value_tool(batch_code: str) -> float:
    """Return the most recent fair value recorded for a batch.

    Args:
        batch_code: Identifier of the stock-award batch.

    Returns:
        Latest fair value per share in USD.
    """

    return get_latest_fair_value(batch_code)


# ──────────────────────────────── Public export ───────────────────────────────

TOOLS = [
    # Core tools required for the optimal reasoning chain
    find_batch_codes_by_type_and_date_tool,
    get_share_awards_thousands_tool,
    get_fair_value_as_of_tool,
    convert_thousands_to_shares_tool,
    multiply_tool,
    dollars_to_millions_tool,
    # Optional / exploratory helpers
    list_all_award_types_tool,
    get_latest_fair_value_tool,
]
