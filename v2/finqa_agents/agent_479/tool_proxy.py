from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as smolagents
compatible tools.  A list named ``TOOLS`` is exported and consumed by
*agent_runner.py*.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# Domain-specific helper functions (backend logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_debt_due_within_12_months,
    get_total_company_debt,
    calculate_percentage,
    list_available_maturity_labels,
    get_consolidated_usd_debt_for_label,
    get_fx_rate_to_usd,
    list_all_tranche_ids,
    get_tranche_currency,
    get_debt_schedule_for_tranche,
)

# ---------------------------------------------------------------------------
# smolagents decorator
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Essential tools – these three are sufficient for the main task
###############################################################################

@_make_tool
def get_debt_due_within_12_months_tool() -> float:  # noqa: D401 – simple wrapper
    """Return the amount of debt (USD-millions) that matures within the next 12 months.

    Args:
        None
    Returns:
        Debt amount due within 12 months, expressed in USD millions.
    """
    return get_debt_due_within_12_months()


@_make_tool
def get_total_company_debt_tool() -> float:
    """Return the company’s total outstanding debt (USD-millions).

    Args:
        None
    Returns:
        Total consolidated debt, expressed in USD millions.
    """
    return get_total_company_debt()


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Express *part* as a percentage of *whole* rounded to a given precision.

    Args:
        part: The numerator of the percentage calculation.
        whole: The denominator of the percentage calculation.
        decimals: Number of decimal places to which the result will be rounded.

    Returns:
        The computed percentage value rounded to ``decimals`` decimal places.
    """
    return calculate_percentage(part, whole, decimals)

###############################################################################
# Supplementary / exploratory tools – not required but useful for inspection
###############################################################################

@_make_tool
def list_available_maturity_labels_tool() -> List[str]:
    """List every maturity label stored in the database.

    Args:
        None
    Returns:
        A list of maturity-bucket labels (e.g. ["2006", "2007", …, "total"]).
    """
    return list_available_maturity_labels()


@_make_tool
def get_consolidated_usd_debt_for_label_tool(label: str) -> float:
    """Return the USD-converted debt amount for a specific maturity label.

    Args:
        label: The maturity bucket label (e.g. "2006", "thereafter", "total").

    Returns:
        Debt amount corresponding to the label, expressed in USD millions.
    """
    return get_consolidated_usd_debt_for_label(label)


@_make_tool
def get_fx_rate_to_usd_tool(currency: str) -> float:
    """Return the FX rate (USD per one unit of *currency*).

    Args:
        currency: ISO-4217 currency code (e.g. "EUR", "JPY").

    Returns:
        The FX conversion rate (float).
    """
    return get_fx_rate_to_usd(currency)


@_make_tool
def list_all_tranche_ids_tool() -> List[int]:
    """Return a list of primary-key IDs of all debt tranches.

    Args:
        None
    Returns:
        List of tranche IDs (integers).
    """
    return list_all_tranche_ids()


@_make_tool
def get_tranche_currency_tool(tranche_id: int) -> str:
    """Return the functional currency of a given tranche.

    Args:
        tranche_id: Primary-key identifier of the debt tranche.

    Returns:
        The currency code (ISO-4217) for the tranche.
    """
    return get_tranche_currency(tranche_id)


@_make_tool
def get_debt_schedule_for_tranche_tool(tranche_id: int) -> List[Tuple[str, float]]:
    """Return the raw (local-currency) maturity schedule for a tranche.

    Args:
        tranche_id: Primary-key identifier of the debt tranche.

    Returns:
        A list of tuples ``(maturity_label, amount_local_mn)``.
    """
    return get_debt_schedule_for_tranche(tranche_id)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    # Core tools (needed for the percentage calculation)
    get_debt_due_within_12_months_tool,
    get_total_company_debt_tool,
    calculate_percentage_tool,
    # Supplementary / distraction tools
    list_available_maturity_labels_tool,
    get_consolidated_usd_debt_for_label_tool,
    get_fx_rate_to_usd_tool,
    list_all_tranche_ids_tool,
    get_tranche_currency_tool,
    get_debt_schedule_for_tranche_tool,
]