from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers defined in ``tools_augmented.py`` as *smolagents* “tool
functions”.  Each wrapper is decorated with ``@_make_tool`` so that
`smolagents` can automatically derive a JSON schema from the function’s type
hints **and** its docstring.  For this reason every argument must be described
explicitly in the docstring – otherwise the library raises a
``DocstringParsingException`` at import-time.

The list called ``TOOLS`` collects all wrapped callables and is imported by
``agent_runner.py``.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# Domain logic – real implementations live in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_amortization_summaries,
    get_years_in_summary,
    get_amortized_amount_for_year,
    get_plant_asset_value,
    get_liability_amount,
    list_random_metrics,
)

# Decorator that converts a plain function into a smolagents Tool object
from smolagents.tools import tool as _make_tool

###############################################################################
# Primary tools – *sufficient* to answer the benchmark question               #
###############################################################################

@_make_tool
def list_amortization_summaries_tool() -> List[Tuple[int, str]]:
    """Return every amortisation summary bucket that exists.

    Returns:
        List[Tuple[int, str]]: A list where each tuple is ``(summary_id, category)``.
    """

    return list_amortization_summaries()


@_make_tool
def get_years_in_summary_tool(summary_id: int) -> List[int]:
    """Return the fiscal years that belong to a particular summary bucket.

    Args:
        summary_id (int): The identifier of the summary bucket as returned by
            :pyfunc:`list_amortization_summaries_tool`.

    Returns:
        List[int]: A sorted list of fiscal years contained in the bucket.
    """

    return get_years_in_summary(summary_id)


@_make_tool
def get_amortized_amount_for_year_tool(year: int) -> int:
    """Return the amount amortised to revenue for a single fiscal year.

    Args:
        year (int): The fiscal year for which the amortised amount is
            requested (e.g., ``2009``).

    Returns:
        int: Amount in *millions* of USD amortised to revenue in ``year``.
    """

    return get_amortized_amount_for_year(year)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################

@_make_tool
def get_plant_asset_value_tool(plant_name: str) -> int:
    """Return the recorded asset value for a given nuclear plant.

    Args:
        plant_name (str): The exact name of the plant (e.g., ``"Indian Point 3"``).

    Returns:
        int: Asset value expressed in *millions* of USD.
    """

    return get_plant_asset_value(plant_name)


@_make_tool
def get_liability_amount_tool(liability_type: str) -> int:
    """Return the balance of a specific liability type.

    Args:
        liability_type (str): Descriptor of the liability (e.g., ``"Decommissioning"``).

    Returns:
        int: Amount in *millions* of USD corresponding to ``liability_type``.
    """

    return get_liability_amount(liability_type)


@_make_tool
def list_random_metrics_tool() -> List[Tuple[str, float]]:
    """Return assorted (metric-name, value) pairs – purely for distraction.

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(metric_name, metric_value)``.
    """

    return list_random_metrics()

###############################################################################
# Toolkit aggregator – imported by agent_runner.py                            #
###############################################################################

TOOLS = [
    # Core tools
    list_amortization_summaries_tool,
    get_years_in_summary_tool,
    get_amortized_amount_for_year_tool,
    # Extra / distraction tools
    get_plant_asset_value_tool,
    get_liability_amount_tool,
    list_random_metrics_tool,
]
