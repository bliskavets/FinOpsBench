from __future__ import annotations

"""tool_proxy.py – exposes the domain helpers as *smolagents* tools
-------------------------------------------------------------------
This module simply turns the raw helper functions implemented in
``tools_augmented.py`` into Tool objects that can be consumed by the
``smolagents`` framework.  The public constant ``TOOLS`` contains **only**
the wrapped tools and is imported by *agent_runner.py*.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    resolve_company_id,
    get_declared_amount,
    list_payment_batches,
    get_batch_tranche_amounts,
    sum_numbers,
    calculate_ratio,
    ratio_to_percentage,
    format_percentage,
    get_latest_equity_issuance,  # optional / noisy helper
)

###############################################################################
# Individual tool wrappers                                                    #
###############################################################################


@_make_tool
def resolve_company_id_tool(company_name: str) -> int:
    """Return the internal numeric *company_id* for the given company name.

    Args:
        company_name: Exact textual name of the company (e.g. "The Hartford").

    Returns:
        Integer identifier uniquely representing the company in the database.
    """

    return resolve_company_id(company_name)


@_make_tool
def get_declared_amount_tool(company_id: int, year: int) -> float:
    """Fetch the amount of dividends *declared* by a company for a given year.

    Args:
        company_id: Internal numeric identifier of the company.
        year: Four-digit fiscal year (e.g. 2004).

    Returns:
        Declared dividend amount (USD millions).
    """

    return get_declared_amount(company_id, year)


@_make_tool
def list_payment_batches_tool(company_id: int, year: int) -> List[int]:
    """List every payment-batch ID associated with a (company, year) tuple.

    Args:
        company_id: Internal numeric identifier of the company.
        year: Fiscal year the dividend relates to.

    Returns:
        A list of integer primary-key IDs, one per payment batch.
    """

    return list_payment_batches(company_id, year)


@_make_tool
def get_batch_tranche_amounts_tool(batch_id: int) -> List[float]:
    """Return the individual tranche amounts for the specified payment batch.

    Args:
        batch_id: Primary-key ID of the dividend payment batch.

    Returns:
        List of floats – one amount per tranche contained in the batch.
    """

    return get_batch_tranche_amounts(batch_id)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Sum up a collection of numeric values.

    Args:
        values: Sequence of floats.

    Returns:
        Arithmetic sum of *values* as a float.
    """

    return sum_numbers(values)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute the ratio ``numerator / denominator``.

    Args:
        numerator: Dividend of the division.
        denominator: Divisor (must be non-zero).

    Returns:
        Floating-point ratio.
    """

    return calculate_ratio(numerator, denominator)


@_make_tool
def ratio_to_percentage_tool(ratio: float) -> float:
    """Convert a ratio (e.g. 0.982) to a 0–100 percentage (e.g. 98.2).

    Args:
        ratio: Numeric ratio.

    Returns:
        Percentage value.
    """

    return ratio_to_percentage(ratio)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric percentage with one decimal place and a % symbol.

    Args:
        value: Percentage value (e.g. 98.2).

    Returns:
        Human-readable string (e.g. "98.2%").
    """

    return format_percentage(value)


# ---------------------------- noise / distraction ---------------------------
@_make_tool
def get_latest_equity_issuance_tool(company_id: int) -> Dict[str, Any]:
    """Return details of the company's most recent equity issuance.

    This helper is *not* required for solving the dividend question; it is
    included merely to mirror the full toolset declared in *tools_augmented*.

    Args:
        company_id: Internal numeric identifier of the company.

    Returns:
        Dictionary with keys ``issue_date``, ``shares`` and ``price``.
    """

    return get_latest_equity_issuance(company_id)


###############################################################################
# Public registry                                                             #
###############################################################################

TOOLS = [
    resolve_company_id_tool,
    get_declared_amount_tool,
    list_payment_batches_tool,
    get_batch_tranche_amounts_tool,
    sum_numbers_tool,
    calculate_ratio_tool,
    ratio_to_percentage_tool,
    format_percentage_tool,
    get_latest_equity_issuance_tool,  # placed last – purely optional
]
