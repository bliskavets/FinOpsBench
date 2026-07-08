from __future__ import annotations

"""tool_proxy.py – wraps the helper functions defined in *tools_augmented.py*
with the `@tool` decorator from HuggingFace's *smolagents* so that they can be
called by a Tool-Calling agent.  Every argument mentioned in a function’s type
signature is explicitly documented in the docstring – this is required because
*smolagents* derives the JSON schema from the docstrings.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers (pure-python, no network I/O)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_acquisition_id_by_target,
    list_asset_line_items,
    get_asset_amount_for_acquisition,
    filter_positive_assets,
    sum_amounts,
    calculate_percentage,
)

###############################################################################
# 🛠️  Wrapper functions exposed to the LLM
###############################################################################


@_make_tool
def list_acquisitions_tool() -> List[Dict]:
    """Return every recorded acquisition.

    Args:
        None

    Returns:
        List[dict]: Each element has the keys
            • ``id`` (int)
            • ``target_name`` (str)
            • ``acquisition_date`` (str, ISO ``YYYY-MM-DD``)
    """
    rows = list_acquisitions()
    return [
        {"id": rid, "target_name": name, "acquisition_date": date}
        for rid, name, date in rows
    ]


@_make_tool
def get_acquisition_id_by_target_tool(target_name: str) -> int:
    """Look up the internal id for an acquisition.

    Args:
        target_name (str): Exact name of the acquired company (case-insensitive).

    Returns:
        int: Primary-key id from the ``acquisitions`` table.
    """
    return get_acquisition_id_by_target(target_name)


@_make_tool
def list_asset_line_items_tool(
    acquisition_id: int,
    *,
    include_negatives: bool = True,
) -> List[Dict]:
    """Return all line-items (assets and/or liabilities) for one acquisition.

    Args:
        acquisition_id (int): Id obtained from ``get_acquisition_id_by_target_tool``.
        include_negatives (bool, optional): When *False*, rows whose ``amount`` is
            negative (liabilities) are omitted. Defaults to *True*.

    Returns:
        List[dict]: Each dict has keys ``name`` (str) and ``amount`` (float, thousands).
    """
    rows = list_asset_line_items(acquisition_id, include_negatives)
    return [{"name": n, "amount": a} for n, a in rows]


@_make_tool
def get_asset_amount_for_acquisition_tool(acquisition_id: int, asset_name: str) -> float:
    """Return the numeric amount (in thousands) for a single line-item.

    Args:
        acquisition_id (int): Id of the acquisition that contains the line-item.
        asset_name (str): Exact label of the asset or liability (case-insensitive).

    Returns:
        float: Stored amount (negative values represent liabilities).
    """
    return get_asset_amount_for_acquisition(acquisition_id, asset_name)


@_make_tool
def filter_positive_assets_tool(asset_items: List[Dict]) -> List[Dict]:
    """Filter a list of asset dictionaries, keeping only positive amounts.

    Args:
        asset_items (List[dict]): Each dict must have ``name`` (str) and
            ``amount`` (float) keys.

    Returns:
        List[dict]: Sub-list where ``amount`` > 0.
    """
    tuples = [(d["name"], float(d["amount"])) for d in asset_items]
    filtered = filter_positive_assets(tuples)
    return [{"name": n, "amount": a} for n, a in filtered]


@_make_tool
def sum_amounts_tool(values: List[float]) -> float:
    """Return the arithmetic sum of numeric values.

    Args:
        values (List[float]): Sequence of numbers.

    Returns:
        float: Sum of ``values``.
    """
    return sum_amounts(values)


@_make_tool
def calculate_percentage_tool(part: float, total: float, precision: int = 2) -> str:
    """Format *part / total* as a percentage string.

    Args:
        part (float): Numerator value.
        total (float): Denominator value – must be non-zero.
        precision (int, optional): Number of decimal places. Defaults to ``2``.

    Returns:
        str: Formatted percentage (e.g., "5.38%").
    """
    return calculate_percentage(part, total, precision)


###############################################################################
# 📤  Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_acquisitions_tool,
    get_acquisition_id_by_target_tool,
    list_asset_line_items_tool,
    get_asset_amount_for_acquisition_tool,
    filter_positive_assets_tool,
    sum_amounts_tool,
    calculate_percentage_tool,
]
