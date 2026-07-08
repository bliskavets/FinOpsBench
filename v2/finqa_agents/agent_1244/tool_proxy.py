from __future__ import annotations

"""
tool_proxy.py
-------------
Exposes the helper-functions in *tools_augmented.py* as **smolagents** tools so
that `agent_runner.py` can construct a `ToolCallingAgent` with them.

For each raw helper we create a thin wrapper that:
1. Adds a clear Google-style docstring so *smolagents* can auto-derive the JSON
   schema.
2. Is decorated with `@smolagents.tools.tool` which converts the callable into a
   Tool object that the agent can invoke through the function name.

The resulting list `TOOLS` is what `agent_runner.py` imports and passes to the
agent.
"""

from typing import Dict, List

import tools_augmented as _t

# ---------------------------------------------------------------------------
# Import the smolagents decorator – fall back to a no-op if the package is
# absent so that this file can still be imported in “direct” execution modes.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – evaluation environment should have it

    def _make_tool(fn=None, **_):  # type: ignore
        """Fallback decorator that returns the original function unchanged."""

        def _decorator(f):  # type: ignore
            return f

        return _decorator if fn is None else _decorator(fn)


# ---------------------------------------------------------------------------
# Core tools (required to compute the correct answer)
# ---------------------------------------------------------------------------

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years that have at least one metric entry.

    Returns:
        List[int]: Sorted list of fiscal years present in the database.
    """

    return _t.list_available_years()


@_make_tool
def list_metrics_for_year_tool(year: int) -> List[str]:
    """List the company-wide metric names recorded for *year*.

    Args:
        year (int): Fiscal year of interest (e.g., ``2017``).

    Returns:
        List[str]: Alphabetically sorted list of metric names.
    """

    return _t.list_metrics_for_year(year)


@_make_tool
def get_company_metric_tool(year: int, metric_name: str) -> float:
    """Fetch a single company-wide metric value.

    Args:
        year (int): Fiscal year (e.g., ``2018``).
        metric_name (str): Metric identifier – e.g. ``"interest_incurred"``.

    Returns:
        float: Metric value expressed in millions of USD.
    """

    return _t.get_company_metric(year, metric_name)


@_make_tool
def get_interest_components_tool(year: int) -> Dict[str, float]:
    """Return interest-related components for a fiscal year.

    Args:
        year (int): Fiscal year (e.g., ``2017``).

    Returns:
        Dict[str, float]: Mapping with keys ``"interest_incurred"`` and
        ``"capitalized_interest"`` (values in millions USD).
    """

    return _t.get_interest_components(year)


# ---------------------------------------------------------------------------
# Distractor / noise tools – included to mimic the real agent environment
# ---------------------------------------------------------------------------

@_make_tool
def get_fx_rate_tool(year: int, currency: str) -> float:
    """Return a fictitious average USD FX rate (irrelevant but available).

    Args:
        year (int): Fiscal year.
        currency (str): ISO currency code, case-insensitive (e.g., ``"EUR"``).

    Returns:
        float: Average FX rate (units of *currency* per USD).
    """

    return _t.get_fx_rate(year, currency)


@_make_tool
def get_note_description_tool(note_id: int) -> str:
    """Retrieve the description text for a financial-statement note.

    Args:
        note_id (int): Numeric note identifier (e.g., ``10``).

    Returns:
        str: Text description of the requested note.
    """

    return _t.get_note_description(note_id)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    # Core
    list_available_years_tool,
    list_metrics_for_year_tool,
    get_company_metric_tool,
    get_interest_components_tool,
    # Noise
    get_fx_rate_tool,
    get_note_description_tool,
]
