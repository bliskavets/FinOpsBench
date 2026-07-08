from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in *tools_augmented.py* as
*smolagents*-compatible tools so that they can be used by the LLM agent
executed via *agent_runner.py*.

The file defines a list `TOOLS` containing the wrapped callables.  Each
wrapper is decorated with `@_make_tool`, which registers the function with
*smolagents* and auto-generates a JSON schema from its docstring – this is
required for correct tool-calling behaviour.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_ipo_id,
    get_ipo_net_proceeds_billion,
    find_redemption_ids,
    get_redemption_meta,
    get_redemption_cash_outflow_billion,
    sum_amounts,
    calculate_percentage,
    get_escrow_funding_amount_billion,
    get_misc_transaction_total,
)

###############################################################################
# Core tools – required for the optimal reasoning path
###############################################################################


@_make_tool
def get_company_ipo_id_tool(company: str) -> int:  # noqa: D401
    """Return the internal *ipo_id* for *company*.

    Args:
        company: Exact legal company name (e.g. "Visa Inc.").

    Returns:
        Integer primary-key identifying the IPO row.
    """

    return get_company_ipo_id(company)


@_make_tool
def get_ipo_net_proceeds_billion_tool(ipo_id: int) -> float:
    """Fetch the net IPO proceeds (billions USD) for a given IPO.

    Args:
        ipo_id: Primary-key of the IPO.

    Returns:
        Net proceeds expressed in **billions** of U.S. dollars.
    """

    return get_ipo_net_proceeds_billion(ipo_id)


@_make_tool
def find_redemption_ids_tool(
    ipo_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    share_class: Optional[str] = None,
    series: Optional[str] = None,
) -> List[int]:
    """List `redemption_id` values satisfying the supplied filters.

    Args:
        ipo_id: IPO identifier to which the redemptions belong.
        start_date: Inclusive lower-bound date (YYYY-MM-DD) or *None*.
        end_date: Inclusive upper-bound date (YYYY-MM-DD) or *None*.
        share_class: Share class filter (e.g. "B", "C") or *None*.
        series: Series filter for class-C shares (e.g. "I") or *None*.

    Returns:
        A list of matching `redemption_id` integers.
    """

    return find_redemption_ids(
        ipo_id,
        start_date=start_date,
        end_date=end_date,
        share_class=share_class,
        series=series,
    )


@_make_tool
def get_redemption_meta_tool(redemption_id: int) -> dict:
    """Retrieve metadata for a redemption.

    Args:
        redemption_id: Primary-key of the redemption event.

    Returns:
        Dict with keys: ``share_class, series, redemption_date, cash_outflow_billion``.
    """

    return get_redemption_meta(redemption_id)


@_make_tool
def get_redemption_cash_outflow_billion_tool(redemption_id: int) -> float:
    """Return the cash-outflow amount (billions USD) for a redemption.

    Args:
        redemption_id: Redemption identifier.

    Returns:
        The ``cash_outflow_billion`` (may be negative).
    """

    return get_redemption_cash_outflow_billion(redemption_id)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of *amounts*.

    Args:
        amounts: List of numeric values.

    Returns:
        Their sum as ``float``.
    """

    return sum_amounts(amounts)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Compute |part| / |whole| * 100 and format as a percentage string.

    Args:
        part: Numerator (absolute value is used).
        whole: Denominator.
        precision: Number of decimal places in the result.

    Returns:
        Percentage string such as ``"70.2%"``.
    """

    return calculate_percentage(part, whole, precision)

###############################################################################
# Supplementary / decoy tools – *not required* for the shortest reasoning path
###############################################################################


@_make_tool
def get_escrow_funding_amount_billion_tool(ipo_id: int) -> float:  # noqa: D401
    """Return the escrow-funding cash movement for an IPO.

    Args:
        ipo_id: IPO identifier.

    Returns:
        Escrow funding amount in billions of dollars (may be negative).
    """

    return get_escrow_funding_amount_billion(ipo_id)


@_make_tool
def get_misc_transaction_total_tool(year: int) -> float:  # noqa: D401
    """Aggregate miscellaneous transaction amounts for *year*.

    Args:
        year: Calendar year (e.g. 2008).

    Returns:
        Sum of ``amount_billion`` for all misc transactions in that year.
    """

    return get_misc_transaction_total(year)

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    # Core tools
    get_company_ipo_id_tool,
    get_ipo_net_proceeds_billion_tool,
    find_redemption_ids_tool,
    get_redemption_meta_tool,
    get_redemption_cash_outflow_billion_tool,
    sum_amounts_tool,
    calculate_percentage_tool,
    # Decoys
    get_escrow_funding_amount_billion_tool,
    get_misc_transaction_total_tool,
]
