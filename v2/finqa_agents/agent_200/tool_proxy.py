from __future__ import annotations

"""tool_proxy.py
Expose the financial-database helpers from tools_augmented.py as *smolagents*
Tools so that they can be consumed by agent_runner.py.

The file simply wraps each low-level helper in the @_make_tool decorator and
collects them into the ``TOOLS`` list that agent_runner.py expects.
"""

from typing import Any, Dict, List, Tuple

from tools_augmented import (
    list_all_classification_codes,
    get_classification_info,
    get_assets_under_classification,
    list_available_years,
    get_asset_amount_for_year,
    get_asset_amount_trend,          # distractor
    get_total_liabilities_for_year,  # distractor
)

# ---------------------------------------------------------------------------
# smolagents dependency (required by the evaluation environment) ------------
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore  # noqa: E402

# ---------------------------------------------------------------------------
# 1️⃣  Wrap every low-level helper with @_make_tool ---------------------------
# ---------------------------------------------------------------------------


@_make_tool
def list_all_classification_codes_tool() -> List[str]:
    """Return every classification code present in the database.

    Returns:
        List of short strings such as ``["CA", "L", ...]``.
    """

    return list_all_classification_codes()


@_make_tool
def get_classification_info_tool(code: str) -> Dict[str, str]:
    """Return metadata for a classification code.

    Args:
        code: A short code like ``"CA"``.

    Returns:
        A dict with keys ``code`` and ``description``.
    """

    return get_classification_info(code)


@_make_tool
def get_assets_under_classification_tool(code: str) -> List[str]:
    """List all asset names that belong to a classification code.

    Args:
        code: Classification code such as ``"CA"``.

    Returns:
        Ordered list of asset names.
    """

    return get_assets_under_classification(code)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year for which any data exists.

    Returns:
        Sorted list of years (e.g., ``[2010, 2011, 2012]``).
    """

    return list_available_years()


@_make_tool
def get_asset_amount_for_year_tool(asset_name: str, fiscal_year: int) -> int:
    """Return the amount (in millions) for an asset in a given fiscal year.

    Args:
        asset_name: Exact asset name (e.g., ``"cash"``).
        fiscal_year: Year such as ``2011``.

    Returns:
        Integer amount in millions.

    Raises:
        ValueError: If no record exists for the asset/year combination.
    """

    amt = get_asset_amount_for_year(asset_name, fiscal_year)
    if amt is None:
        raise ValueError(f"No data for {asset_name!r} in {fiscal_year}.")
    return amt


# ------------------------------
# Supplementary / distractor tools
# ------------------------------


@_make_tool
def get_asset_amount_trend_tool(asset_name: str) -> List[Tuple[int, int]]:
    """Return the full (year, amount) trend for an asset.

    Args:
        asset_name: Asset whose trend is requested.

    Returns:
        List of ``(year, amount)`` tuples sorted by year.
    """

    return get_asset_amount_trend(asset_name)


@_make_tool
def get_total_liabilities_for_year_tool(fiscal_year: int) -> int:
    """Return the aggregate amount classified as liabilities for a year.

    Args:
        fiscal_year: Four-digit year (e.g., ``2011``).

    Returns:
        Integer total (can be negative).
    """

    return get_total_liabilities_for_year(fiscal_year)


# ---------------------------------------------------------------------------
# 2️⃣  Aggregate into the TOOLS list (order is not critical) ------------------
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_classification_codes_tool,
    get_classification_info_tool,
    get_assets_under_classification_tool,
    list_available_years_tool,
    get_asset_amount_for_year_tool,
    # Distractors ---------------------------------------------------------
    get_asset_amount_trend_tool,
    get_total_liabilities_for_year_tool,
]
