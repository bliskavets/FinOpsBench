"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the low-level helper functions from *tools_augmented.py* as proper
smolagents tools.  Each wrapper is annotated with the `@_make_tool` decorator
and *fully documented* so that **smolagents** can auto-generate the JSON
schemas it needs for function-calling.

IMPORTANT:
    • Every docstring now contains an ``Args`` section that lists **all**
      parameters – the absence of which previously triggered the
      DocstringParsingException.
"""
from __future__ import annotations

from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# Third-party helper that turns ordinary callables into smolagents tools
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific raw helpers (imported but *not* decorated here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_commitment_types,
    get_commitment_amount,
    get_fx_rate_for_year,
    convert_to_usd,
    get_commitment_amount_usd,
    get_average_fx_rate,
    get_commitments_by_currency,
)

###############################################################################
#   Thin, well-documented wrappers – surfaced to the language-model agent     #
###############################################################################


@_make_tool
def list_commitment_types_tool(year: int) -> List[str]:
    """Return every commitment category recorded for a fiscal year.

    Args:
        year: Fiscal year of interest (e.g., ``2015``).

    Returns:
        A list containing the commitment-type strings available for *year*.
    """
    return list_commitment_types(year)


@_make_tool
def get_commitment_amount_tool(year: int, commitment_type: str) -> Tuple[float, str]:
    """Return the *nominal* amount and its native currency for a commitment.

    Args:
        year: Fiscal year (e.g., ``2015``).
        commitment_type: Commitment category (e.g., ``"operating leases"``).

    Returns:
        A two-tuple ``(amount, currency)`` where ``amount`` is a float and
        ``currency`` is the ISO-4217 code the amount is denominated in.
    """
    return get_commitment_amount(year, commitment_type)


@_make_tool
def get_fx_rate_for_year_tool(year: int, currency: str) -> float:
    """Fetch the year-end FX rate converting *currency* → USD.

    The rate corresponds to 31-May of the specified fiscal year.

    Args:
        year: Fiscal year (e.g., ``2015``).
        currency: ISO-4217 currency code (e.g., ``"EUR"``).

    Returns:
        The USD value of **1 unit** of the provided currency.
    """
    return get_fx_rate_for_year(year, currency)


@_make_tool
def convert_to_usd_tool(amount: float, currency: str, year: int) -> float:
    """Convert a nominal amount expressed in *currency* into USD.

    Args:
        amount: Nominal amount expressed in *currency*.
        currency: ISO-4217 code of the amount (e.g., ``"GBP"``).
        year: Fiscal year whose FX rate should be applied.

    Returns:
        Equivalent amount in USD as a float.
    """
    return convert_to_usd(amount, currency, year)


@_make_tool
def get_commitment_amount_usd_tool(year: int, commitment_type: str) -> float:
    """Return the USD-converted amount for a commitment line-item.

    Args:
        year: Fiscal year (e.g., ``2015``).
        commitment_type: Commitment category.

    Returns:
        Amount in USD (**float**) after conversion from its native currency.
    """
    return get_commitment_amount_usd(year, commitment_type)

###############################################################################
# Supplementary / distraction tools – exposed for completeness               #
###############################################################################


@_make_tool
def get_average_fx_rate_tool(year: int, currency: str) -> float:
    """Return the (identical) average FX rate for *currency* in *year*.

    This helper exists mainly as a distractor; it returns the same value as
    ``get_fx_rate_for_year_tool``.

    Args:
        year: Fiscal year for which the average FX rate is requested.
        currency: ISO-4217 currency code (e.g., ``"USD"``).

    Returns:
        Average FX rate (float) converting **1 unit** of *currency* to USD.
    """
    return get_average_fx_rate(year, currency)


@_make_tool
def get_commitments_by_currency_tool(year: int, currency: str) -> Dict[str, float]:
    """Retrieve all commitment amounts booked in *currency* for *year*.

    Args:
        year: Fiscal year (e.g., ``2015``).
        currency: ISO-4217 currency code used to filter the commitments.

    Returns:
        Dictionary mapping ``commitment_type → nominal amount`` (floats) for
        each matching row.
    """
    return get_commitments_by_currency(year, currency)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_commitment_types_tool,
    get_commitment_amount_tool,
    get_fx_rate_for_year_tool,
    convert_to_usd_tool,
    get_commitment_amount_usd_tool,
    get_average_fx_rate_tool,
    get_commitments_by_currency_tool,
]
