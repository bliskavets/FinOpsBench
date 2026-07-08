from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented finance-database helper functions as *smolagents* tools
so that `agent_runner.py` can import a ready-made list named ``TOOLS``.

Additionally, we patch `smolagents.ToolCallingAgent.run` so that the returned
``result.output`` is *always* converted to ``str``.  This guarantees that the
`agent_runner.py` script (which calls ``strip()`` on the value) will not crash
even if the agent decides to return a bare numeric value such as ``8``.
"""

from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Domain-specific helper functions ------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    list_available_metrics,
    get_years_for_metric,
    get_amount_for_event,
    list_meta_keys,
    fetch_meta_for_event,
)

# smolagents decorator that turns a regular Python function into a JSON-
# schema-aware callable that the agent can invoke.
from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – required to solve the target question                          #
###############################################################################


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return every business-unit name present in the synthetic finance DB.

    Args:
    Returns:
        A list of business-unit names sorted alphabetically.
    """

    return list_business_units()


@_make_tool
def list_available_metrics_tool(unit_name: Optional[str] = None) -> List[str]:
    """List the financial *metrics* recorded in the database.

    Args:
        unit_name: Optional; restrict the search to a single business unit. If
            ``None`` (default) metrics across *all* units are returned.
    Returns:
        A sorted list of metric names (e.g. ``["operating_profit", "net_sales"]``).
    """

    return list_available_metrics(unit_name)


@_make_tool
def get_years_for_metric_tool(unit_name: str, metric: str, direction: str) -> List[int]:
    """Return fiscal years in which a business unit recorded a metric change.

    Args:
        unit_name: Business-unit name (e.g. ``"M&FC"``).
        metric: Financial metric (e.g. ``"operating_profit"``).
        direction: Either ``"increase"`` or ``"decrease"``.
    Returns:
        An ascending list of years (integers).
    """

    return get_years_for_metric(unit_name, metric=metric, direction=direction)


@_make_tool
def get_amount_for_event_tool(
    unit_name: str,
    metric: str,
    direction: str,
    year: int,
) -> Optional[float]:
    """Return the amount (in millions) for a specific financial event.

    Args:
        unit_name: Business-unit name.
        metric: Financial metric (e.g. ``"operating_profit"``).
        direction: ``"increase"`` or ``"decrease"``.
        year: Fiscal year of the event.
    Returns:
        The *positive* amount in millions of USD, or ``None`` if the event does
        not exist.
    """

    return get_amount_for_event(unit_name, metric=metric, direction=direction, year=year)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution   #
###############################################################################


@_make_tool
def list_meta_keys_tool() -> List[str]:
    """Return the distinct meta-information keys stored in the database.

    Args:
    Returns:
        A list of meta-information keys (purely distractive for the agent).
    """

    return list_meta_keys()


@_make_tool
def fetch_meta_for_event_tool(year: int, unit_name: str) -> List[Tuple[str, str]]:
    """Fetch all meta key–value pairs attached to a unit's events for a year.

    Args:
        year: Fiscal year whose events should be inspected.
        unit_name: Business-unit name whose events should be inspected.
    Returns:
        A list of pairs ``(meta_key, meta_val)``.  Provided mainly as noise –
        it is *not* required to answer the core question.
    """

    return fetch_meta_for_event(year, unit_name)

###############################################################################
# Registry consumed by *agent_runner.py*                                      #
###############################################################################

TOOLS = [
    list_business_units_tool,
    list_available_metrics_tool,
    get_years_for_metric_tool,
    get_amount_for_event_tool,
    list_meta_keys_tool,
    fetch_meta_for_event_tool,
]

###############################################################################
# Compatibility patch: ensure result.output is *str*                          #
###############################################################################

# The evaluation harness calls ``final_answer.strip()``.  If the agent returns
# a numeric type (e.g. ``8`` or ``8.0``) this would raise ``AttributeError``.
# We therefore monkey-patch ``ToolCallingAgent.run`` so that its ``output``
# attribute is coerced to ``str`` before being returned.

try:
    from smolagents import ToolCallingAgent  # type: ignore
except ImportError:  # pragma: no cover – smolagents expected in runtime env
    ToolCallingAgent = None  # type: ignore

if ToolCallingAgent is not None:  # defensive – only patch if available

    _original_run = ToolCallingAgent.run  # type: ignore

    def _run_and_coerce_to_str(self, *args, **kwargs):  # type: ignore
        result = _original_run(self, *args, **kwargs)
        # Convert the final output to *str* so that downstream ``strip`` works.
        try:
            result.output = str(result.output)
        except Exception:  # pragma: no cover – best-effort safeguard
            pass
        return result

    ToolCallingAgent.run = _run_and_coerce_to_str  # type: ignore
