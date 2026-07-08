from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the domain-specific helper functions found in
``tools_augmented.py`` as *smolagents* tools so that **agent_runner.py** can
build a ``ToolCallingAgent`` without importing the full, original agent
implementation.

For complete parity with the original environment we:
1. Make sure the SQLite database backing the tools exists (create it on the
   fly if missing).
2. Wrap every public function in ``tools_augmented.py`` with the
   ``@smolagents.tools.tool`` decorator so *smolagents* can build a JSON schema
   for each callable.
3. Publish a ``TOOLS`` list that ``agent_runner.py`` imports and feeds to the
   agent.
"""

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite DB exists *before* any tool executes.
# ---------------------------------------------------------------------------
from pathlib import Path
from typing import Any, Dict, List, Optional  # noqa: F401 (exported in type hints)

from synthetic_db_generator_augmented import build_augmented_db

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _ensure_database_exists() -> None:
    """Create the augmented finance DB if it is not already present."""

    if not _DB_PATH.exists():
        build_augmented_db(_DB_PATH)


_ensure_database_exists()

# ---------------------------------------------------------------------------
# Import **raw** domain helpers that we will expose as tools.
# ---------------------------------------------------------------------------
from tools_augmented import (  # isort: skip  # noqa: E402
    search_acquisition_by_name,
    get_final_purchase_price,
    get_allocation_for_category,
    list_categories_for_acquisition,
    calculate_percentage,
    get_synergy_npv,
    get_total_earnout_max_payout,
)

# ---------------------------------------------------------------------------
# smolagents wrapper decorator
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # noqa: E402

###############################################################################
#                             T O O L   W R A P P E R S                      #
###############################################################################


@_make_tool
def search_acquisition_by_name_tool(partial_name: str) -> List[Dict[str, Any]]:
    """Find acquisitions whose *target_name* contains **partial_name**.

    Args:
        partial_name: Case-insensitive substring to search for.

    Returns:
        List of dicts with keys ``id`` (int) and ``name`` (str).
    """

    return search_acquisition_by_name(partial_name)


@_make_tool
def get_final_purchase_price_tool(acquisition_id: int) -> float:
    """Return the final purchase price for the specified acquisition (kUSD).

    Args:
        acquisition_id: Primary-key identifier for the acquisition.

    Returns:
        Final purchase price expressed in *thousands* of US dollars.
    """

    return get_final_purchase_price(acquisition_id)


@_make_tool
def get_allocation_for_category_tool(acquisition_id: int, category_name: str) -> float:
    """Return the amount allocated to *category_name* (kUSD).

    Args:
        acquisition_id: Primary-key identifier for the acquisition.
        category_name: Purchase-price allocation label (case-insensitive).

    Returns:
        Monetary amount assigned to the category in *thousands* of USD.
    """

    return get_allocation_for_category(acquisition_id, category_name)


@_make_tool
def list_categories_for_acquisition_tool(acquisition_id: int) -> List[Dict[str, Any]]:
    """List every allocation line-item for an acquisition.

    Args:
        acquisition_id: Primary-key identifier for the acquisition.

    Returns:
        List of dicts with keys ``category`` (str) and ``amount`` (float).
    """

    return list_categories_for_acquisition(acquisition_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole* rounded to *decimals* places.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of decimal places (default **1**).

    Returns:
        Percentage string, e.g. "16.8%".
    """

    return calculate_percentage(part, whole, decimals)


# ------------------------------ Distractor tools ---------------------------


@_make_tool
def get_synergy_npv_tool(acquisition_name: str) -> float:
    """Fetch the Net Present Value of synergy estimates (decoy).

    Args:
        acquisition_name: Exact acquisition target name.

    Returns:
        Synergy NPV in *thousands* of USD.
    """

    return get_synergy_npv(acquisition_name)


@_make_tool
def get_total_earnout_max_payout_tool(acquisition_name: str) -> float:
    """Return the maximum earn-out payout for an acquisition (decoy).

    Args:
        acquisition_name: Exact acquisition target name.

    Returns:
        Maximum earn-out payable in *thousands* of USD.
    """

    return get_total_earnout_max_payout(acquisition_name)


###############################################################################
# Public constant imported by *agent_runner.py*                               #
###############################################################################

TOOLS = [
    search_acquisition_by_name_tool,
    get_final_purchase_price_tool,
    get_allocation_for_category_tool,
    list_categories_for_acquisition_tool,
    calculate_percentage_tool,
    get_synergy_npv_tool,              # distractor
    get_total_earnout_max_payout_tool, # distractor
]
