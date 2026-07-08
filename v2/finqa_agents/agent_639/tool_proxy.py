from __future__ import annotations

"""tool_proxy.py
Expose the augmented-finance helper functions as *smolagents* tools so that
agent_runner.py can import and use them.

Each wrapper is decorated with `@_make_tool`, which turns a normal Python
function into a *smolagents* `Tool` object (i.e. it adds the JSON schema used
for function-calling LLMs).  All arguments are documented in the docstring so
that the decorator can infer their types.
"""

from typing import List, Dict

from tools_augmented import (
    fetch_obligation_amount,
    calculate_percentage,
    list_all_entities,
    list_periods,
    fetch_entity_obligations_across_periods,
    aggregate_obligations,
    fetch_unrelated_metric,
)
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# CORE TOOLS – required for the optimal reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def fetch_obligation_amount_tool(entity_name: str, period: str) -> float:
    """Return the obligation amount (in millions of USD) for one entity.

    Args:
        entity_name: Entity name, e.g. "bank" or "total".
        period: Reporting period label, e.g. "2011" or "thereafter".

    Returns:
        Obligation amount for that entity/period.
    """
    return fetch_obligation_amount(entity_name, period)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute (numerator / denominator) × 100 rounded to *precision* decimals.

    Args:
        numerator: The part value.
        denominator: The whole value.
        precision: Number of decimal places to keep (default 2).

    Returns:
        Percentage value rounded to *precision* places.
    """
    return calculate_percentage(numerator, denominator, precision)


# ---------------------------------------------------------------------------
# SUPPLEMENTARY / NOISE TOOLS – not strictly needed but exposed for parity
# ---------------------------------------------------------------------------


@_make_tool
def list_all_entities_tool() -> List[str]:
    """List every entity name present in the synthetic finance DB.

    Returns:
        Alphabetically-sorted list of entity names.
    """
    return list_all_entities()


@_make_tool
def list_periods_tool() -> List[str]:
    """Return all available reporting-period labels.

    Returns:
        List of period labels (e.g. "2011", "thereafter").
    """
    return list_periods()


@_make_tool
def fetch_entity_obligations_across_periods_tool(entity_name: str) -> Dict[str, float]:
    """Fetch obligation amounts for *all* periods of a given entity.

    Args:
        entity_name: Entity whose obligations you want (e.g. "non-bank").

    Returns:
        Mapping {period_label: amount}.
    """
    return fetch_entity_obligations_across_periods(entity_name)


@_make_tool
def aggregate_obligations_tool(entity_names: List[str], period: str) -> float:
    """Sum obligations for multiple entities in a single period.

    Args:
        entity_names: List of entity names to aggregate.
        period: Period label to aggregate over.

    Returns:
        Total obligation across the given entities for the given period.
    """
    return aggregate_obligations(entity_names, period)


@_make_tool
def fetch_unrelated_metric_tool(entity_name: str, period: str, metric_name: str) -> float:
    """Return a completely unrelated metric (decoy).

    Args:
        entity_name: Entity for which to fetch the metric.
        period: Reporting period label.
        metric_name: Name of the metric (e.g. "risk_weighted_assets").

    Returns:
        Floating-point value of the requested metric.
    """
    return fetch_unrelated_metric(entity_name, period, metric_name)


# ---------------------------------------------------------------------------
# List exported to agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    fetch_obligation_amount_tool,
    calculate_percentage_tool,
    list_all_entities_tool,
    list_periods_tool,
    fetch_entity_obligations_across_periods_tool,
    aggregate_obligations_tool,
    fetch_unrelated_metric_tool,
]