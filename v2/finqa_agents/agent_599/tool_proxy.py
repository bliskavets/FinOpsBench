from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as `smolagents`
Tools.  Each helper is wrapped with `@_make_tool` so that the *smolagents*
framework can auto-generate a JSON schema from the function signature **and**
its Google-style docstring.

IMPORTANT:  The `smolagents` schema generator is strict – every parameter that
appears in the function signature **must** be documented in the docstring.  A
missing description triggers a `DocstringParsingException`.  Therefore every
wrapper below provides a concise description for *all* parameters and for the
return value.
"""

from typing import List, Tuple, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the low-level domain helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_discontinued_segments,
    get_segment_id_by_name,
    get_segment_net_sales,
    get_segment_operating_income,
    compute_return_on_sales,
    # Distractor helpers
    get_segment_assets,
    list_all_segments,
    compute_percentage,
)

###############################################################################
# Core tools (required to solve the task)                                    #
###############################################################################


@_make_tool
def list_discontinued_segments_tool() -> List[Tuple[int, str]]:
    """Return every business segment that is flagged as **discontinued**.

    Returns:
        List[Tuple[int, str]]: Each tuple contains ``(segment_id, segment_name)``.
    """

    return list_discontinued_segments()


@_make_tool
def get_segment_id_by_name_tool(name: str) -> int:
    """Translate a human-readable segment name to the internal ``segment_id``.

    Args:
        name (str): The segment name (e.g. "Glass").

    Returns:
        int: The corresponding internal ``segment_id``.
    """

    return get_segment_id_by_name(name)


@_make_tool
def get_segment_net_sales_tool(segment_id: int, year: int) -> float:
    """Return *net sales* for a given segment and fiscal year.

    Args:
        segment_id (int): Internal identifier of the segment.
        year (int): Fiscal year (e.g. 2017).

    Returns:
        float: Net sales expressed in **millions of USD**.
    """

    return get_segment_net_sales(segment_id, year)


@_make_tool
def get_segment_operating_income_tool(segment_id: int, year: int) -> float:
    """Return *operating income* for a given segment and fiscal year.

    Args:
        segment_id (int): Internal identifier of the segment.
        year (int): Fiscal year (e.g. 2017).

    Returns:
        float: Operating income expressed in **millions of USD**.
    """

    return get_segment_operating_income(segment_id, year)


@_make_tool
def compute_return_on_sales_tool(
    operating_income: float,
    net_sales: float,
    precision: int = 1,
) -> str:
    """Compute and format return-on-sales (ROS).

    Args:
        operating_income (float): Operating income in millions of USD.
        net_sales (float): Net sales in millions of USD.
        precision (int, optional): Number of decimal places to keep. Defaults to ``1``.

    Returns:
        str: ROS formatted as a percentage string, e.g. "13.8%".
    """

    return compute_return_on_sales(operating_income, net_sales, precision)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################


@_make_tool
def get_segment_assets_tool(segment_id: int, year: int) -> float:
    """Return total assets for a segment / year (distractor).

    Args:
        segment_id (int): Internal identifier of the segment.
        year (int): Fiscal year.

    Returns:
        float: Total assets in millions of USD.
    """

    return get_segment_assets(segment_id, year)


@_make_tool
def list_all_segments_tool() -> List[Dict[str, Any]]:
    """Return metadata for *all* business segments (distractor).

    Returns:
        List[Dict[str, Any]]: A list of segment metadata dictionaries.
    """

    return list_all_segments()


@_make_tool
def compute_percentage_tool(
    numerator: float,
    denominator: float,
    precision: int = 2,
) -> str:
    """Generic helper to compute a percentage (distractor).

    Args:
        numerator (float): The numerator value.
        denominator (float): The denominator value.
        precision (int, optional): Decimal places to keep. Defaults to ``2``.

    Returns:
        str: The formatted percentage string.
    """

    return compute_percentage(numerator, denominator, precision)

# ---------------------------------------------------------------------------
# Registry expected by *agent_runner.py*                                     #
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools
    list_discontinued_segments_tool,
    get_segment_id_by_name_tool,
    get_segment_net_sales_tool,
    get_segment_operating_income_tool,
    compute_return_on_sales_tool,
    # Distractors – included for completeness
    get_segment_assets_tool,
    list_all_segments_tool,
    compute_percentage_tool,
]
