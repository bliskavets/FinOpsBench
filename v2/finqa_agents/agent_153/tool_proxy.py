from __future__ import annotations

"""tool_proxy.py

Expose the helper functions in ``tools_augmented.py`` as *smolagents* tools
so that `agent_runner.py` can import the list ``TOOLS`` and build a
``ToolCallingAgent``.  All wrappers are decorated with
``@smolagents.tools.tool`` which auto-generates the JSON schema that the
OpenAI Function-Calling API expects.

IMPORTANT:  *smolagents* verifies that every argument appearing in a tool’s
signature is documented in the docstring **Args** section.  A missing
argument description will raise a ``DocstringParsingException`` at import
time.  Therefore each wrapper below has a fully-specified docstring.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_metric_human_names,
    resolve_metric_name,
    get_metric_values,
    # – distraction helpers –
    list_open_tax_audits,
    get_exchange_rate,
)

###############################################################################
#                               Core tools                                   #
###############################################################################


@_make_tool
def list_all_metric_human_names_tool() -> List[str]:
    """Return every human-readable metric title stored in the data warehouse.

    Args:
        None
    Returns:
        A list of descriptive metric titles (e.g. ``["Operating Income", …]``).
    """
    return list_all_metric_human_names()


@_make_tool
def resolve_metric_name_tool(human_readable: str) -> str:
    """Translate *human_readable* into its canonical internal identifier.

    Args:
        human_readable: The exact display label of the metric,
            e.g. "Net provision for interest and penalties".

    Returns:
        The canonical ``metric_name`` string that downstream APIs expect
        (e.g. ``"net_provision_interest_penalties"``).
    """
    return resolve_metric_name(human_readable)


@_make_tool
def get_metric_values_tool(metric_name: str, start_year: int, end_year: int) -> Dict[str, float]:
    """Fetch *metric_name* for every fiscal year in ``[start_year, end_year]``.

    Args:
        metric_name: Canonical identifier obtained via ``resolve_metric_name``.
        start_year:  First fiscal year in the range (inclusive).
        end_year:    Last fiscal year in the range (inclusive). Must be
            greater than or equal to *start_year*.

    Returns:
        A mapping ``{"<year>": value}`` where the keys are **strings** (to
        satisfy JSON object-key requirements) and the values are floats
        representing the metric’s magnitude in its native unit (typically
        millions of USD).
    """

    raw: Dict[int, float] = get_metric_values(metric_name, start_year, end_year)
    # Convert int keys → str keys so that the JSON schema produced by
    # *smolagents* is valid (JSON object keys must be strings).
    return {str(year): value for year, value in raw.items()}


###############################################################################
#                           Distraction tools                                #
###############################################################################


@_make_tool
def list_open_tax_audits_tool() -> List[List]:
    """Return jurisdictions with *open* tax audits and their exposure.

    Args:
        None
    Returns:
        A list of two-element lists ``[jurisdiction, potential_exposure_musd]``.
    """
    return [list(t) for t in list_open_tax_audits()]


@_make_tool
def get_exchange_rate_tool(date_iso: str, currency: str) -> Optional[float]:
    """Fetch the USD exchange rate for *currency* on *date_iso*.

    Args:
        date_iso: ISO-8601 date string, e.g. "2017-12-31".
        currency: Three-letter ISO currency code, e.g. "EUR".

    Returns:
        The spot USD exchange rate as a float, or ``None`` if no data exists
        for the supplied parameters.
    """
    return get_exchange_rate(date_iso, currency)


###############################################################################
#                               Public list                                  #
###############################################################################

TOOLS = [
    list_all_metric_human_names_tool,
    resolve_metric_name_tool,
    get_metric_values_tool,
    # distractions
    list_open_tax_audits_tool,
    get_exchange_rate_tool,
]