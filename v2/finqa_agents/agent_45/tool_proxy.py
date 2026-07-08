from __future__ import annotations

"""tool_proxy.py
This module exposes the helper functions contained in *tools_augmented.py*
as *smolagents*-compatible tools.  Each wrapper is decorated with
`@smolagents.tools.tool` and must contain a Google-style docstring that
explicitly documents **all** parameters and the return value — otherwise the
`smolagents` JSON-schema generator raises an exception.

Only the wrappers are exported; the original functions remain untouched.  A
public list called ``TOOLS`` is provided for *agent_runner.py* to import.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_on_date,
    list_asset_categories,
    get_assets_by_category,
    list_liabilities,
    get_fx_rates,
    sum_amounts,
    compute_percentage,
)

###############################################################################
#                           Primary domain tools                              #
###############################################################################


@_make_tool
def list_acquisitions_on_date_tool(date_iso: str) -> List[Dict[str, Any]]:
    """Return all acquisitions whose *acquisition_date* equals ``date_iso``.

    Args:
        date_iso: Date in ISO format ``YYYY-MM-DD`` (e.g. "2007-01-29").

    Returns:
        A list of dictionaries, each with the keys ``id``, ``company_name`` and
        ``total_purchase_price`` (amount in USD millions).
    """

    return list_acquisitions_on_date(date_iso)


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """Return every asset *category_name* present in the database.

    Args:
        None

    Returns:
        A list of category names sorted alphabetically.
    """

    return list_asset_categories()


@_make_tool
def get_assets_by_category_tool(acquisition_id: int, category_name: str) -> List[Dict[str, Any]]:
    """Return asset rows that belong to ``category_name`` for an acquisition.

    Args:
        acquisition_id: Numeric primary key of the acquisition (e.g. ``1``).
        category_name:  Name of the asset category (case insensitive),
            for example ``"Goodwill"``.

    Returns:
        A list of dictionaries with keys ``asset_name`` and ``amount``.
    """

    return get_assets_by_category(acquisition_id, category_name)

###############################################################################
#                    Supplementary / distraction tools                        #
###############################################################################


@_make_tool
def list_liabilities_tool(acquisition_id: int) -> List[Dict[str, Any]]:
    """Return liability rows linked to an acquisition (mainly noise).

    Args:
        acquisition_id: Numeric identifier of the acquisition.

    Returns:
        A list of dictionaries with keys ``liability_name`` and ``amount``.
    """

    return list_liabilities(acquisition_id)


@_make_tool
def get_fx_rates_tool(date_iso: str) -> List[Dict[str, Any]]:
    """Return the FX rates stored for a specific calendar date.

    Args:
        date_iso: Date in ISO format ``YYYY-MM-DD``.

    Returns:
        A list of dictionaries with keys ``currency`` and ``rate``.
    """

    return get_fx_rates(date_iso)

###############################################################################
#                         Helper / math utilities                             #
###############################################################################


@_make_tool
def sum_amounts_tool(records: List[dict], value_key: str = "amount") -> float:
    """Sum the numeric field ``value_key`` over a list of record dictionaries.

    Args:
        records:   List of dictionaries (for example the result of
            ``get_assets_by_category_tool``).
        value_key: The key whose numeric values should be aggregated.  Defaults
            to ``"amount"``.

    Returns:
        The total of all ``records[i][value_key]`` values, rounded to 4
        decimal places.
    """

    return sum_amounts(records, value_key=value_key)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Compute a percentage with configurable rounding.

    Args:
        numerator:   The numerator of the fraction.
        denominator: The denominator of the fraction (must be non-zero).
        decimals:    Number of decimal places to round the result to; default
            is ``1``.

    Returns:
        ``(numerator / denominator) * 100`` rounded to ``decimals`` places.
    """

    return compute_percentage(numerator, denominator, decimals)

###############################################################################
#                            Public export                                    #
###############################################################################

TOOLS = [
    list_acquisitions_on_date_tool,
    list_asset_categories_tool,
    get_assets_by_category_tool,
    # Distraction tools – included to mirror the system prompt
    list_liabilities_tool,
    get_fx_rates_tool,
    # Helper utilities
    sum_amounts_tool,
    compute_percentage_tool,
]
