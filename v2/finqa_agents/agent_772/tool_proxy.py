from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin *adapter* layer that re-exports every helper function contained in
`tools_augmented.py` as a JSON-schema–aware tool understood by the
*smolagents* library.  The wrappers add nothing beyond a Google-style
doc-string – their sole purpose is to let `agent_runner.py` import a single
`TOOLS` list and pass it straight to `smolagents.ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers that do the real work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years,
    list_afudc_metric_names,
    get_metric_id,
    get_afudc_amount,
    get_environmental_reserve,  # decoy
    get_derivative_position,    # decoy
)

###############################################################################
#                     🚀  Public wrappers consumed by LLM  🚀                 #
###############################################################################

@_make_tool
def list_years_tool() -> List[int]:
    """Return all distinct calendar years stored in the synthetic DB.

    Returns:
        List[int]: Sorted list of calendar years (e.g. `[2015, 2016, 2017]`).
    """

    return list_years()


@_make_tool
def list_afudc_metric_names_tool() -> List[str]:
    """Return every metric name that belongs to the *AFUDC* category.

    Returns:
        List[str]: All AFUDC metric names, including potential decoys.
    """

    return list_afudc_metric_names()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a human-readable *metric_name* into its internal identifier.

    Args:
        metric_name (str): Exact name taken from `list_afudc_metric_names_tool()`.

    Returns:
        int: Primary-key from the *metrics* table that corresponds to
            *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_afudc_amount_tool(year: int, metric_id: int) -> float:
    """Return the AFUDC amount (in millions USD) for a given *year* and *metric*.

    Args:
        year (int): Calendar year, e.g. `2016`.
        metric_id (int): Identifier obtained via `get_metric_id_tool()`.

    Returns:
        float: AFUDC amount expressed in **millions** of U.S. dollars.
    """

    return get_afudc_amount(year, metric_id)


# ---------------------------------------------------------------------------
#                           🎲  Decoy helpers  🎲
# ---------------------------------------------------------------------------

@_make_tool
def get_environmental_reserve_tool(year: int) -> float:
    """(Decoy) Return the environmental reserve for *year*.

    Args:
        year (int): Calendar year.

    Returns:
        float: Environmental reserve in millions USD.
    """

    return get_environmental_reserve(year)


@_make_tool
def get_derivative_position_tool(as_of: str) -> float:
    """(Decoy) Return the derivative position for a given trade date.

    Args:
        as_of (str): ISO-formatted trade date (e.g. "2020-01-15").

    Returns:
        float: Position value in millions USD.
    """

    return get_derivative_position(as_of)


# ---------------------------------------------------------------------------
# Public export – exactly what `agent_runner.py` expects
# ---------------------------------------------------------------------------
TOOLS = [
    list_years_tool,
    list_afudc_metric_names_tool,
    get_metric_id_tool,
    get_afudc_amount_tool,
    # decoys – included intentionally
    get_environmental_reserve_tool,
    get_derivative_position_tool,
]
