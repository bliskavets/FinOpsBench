from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions implemented in *tools_augmented.py*
through HuggingFace *smolagents* JSON-schema wrappers so that `agent_runner.py`
can simply import a list called ``TOOLS``.

The only fix compared with the previous (failing) version is that every
wrapper’s docstring now **fully documents its parameters**, as required by
*smolagents*’ JSON-schema generator.  Without these argument descriptions the
package raises a ``DocstringParsingException``.
"""

from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_gaap_nonoperating_income,
    list_nci_impacts,
    list_nonoperating_adjustments,
    sum_values,
    calculate_percentage,
    get_noisy_metric,
    list_available_noisy_metrics,
)

# ---------------------------------------------------------------------------
# Try to import the *smolagents* decorator; create a dumb passthrough if the
# library is not available so that the module can still be imported (e.g. when
# running the unit tests without Internet / API credentials).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – defensive fallback

    def _make_tool(fn):  # type: ignore
        """Fallback no-op decorator used when *smolagents* is unavailable."""

        return fn

# ---------------------------------------------------------------------------
# Wrapper functions – each decorated with @_make_tool so *smolagents* can turn
# them into JSON-schema Tool objects at runtime.
# ---------------------------------------------------------------------------


@_make_tool
def get_gaap_nonoperating_income_tool(year: int) -> float:  # noqa: D401
    """Return GAAP non-operating income (expense) for a fiscal year.

    Args:
        year: Fiscal year of interest (e.g., ``2013``).

    Returns:
        The GAAP non-operating income (expense) expressed in **millions of
        USD**.  Positive values represent income, negative values expenses.
    """

    return get_gaap_nonoperating_income(year)


@_make_tool
def list_nci_impacts_tool(year: int) -> List[Dict[str, float]]:  # noqa: D401
    """List each Net-Income-attributable-to-NCI impact for the given year.

    Args:
        year: Fiscal year to query.

    Returns:
        A list of dictionaries where each dictionary contains:
            • ``impact_name`` – textual label of the NCI item.
            • ``value``        – monetary amount (millions USD).
    """

    return list_nci_impacts(year)


@_make_tool
def list_nonoperating_adjustments_tool(year: int, category: Optional[str] = None) -> List[Dict[str, float]]:  # noqa: E501
    """Return management adjustments applied to non-operating income.

    Args:
        year:      Fiscal year to query.
        category:  Optional category filter; if ``None`` (default) all
                    adjustments are returned.

    Returns:
        A list of dictionaries, each holding:
            • ``adj_name`` – label of the adjustment.
            • ``value``    – monetary amount (millions USD).
            • ``category`` – adjustment category.
    """

    return list_nonoperating_adjustments(year, category=category)  # type: ignore[arg-type]


@_make_tool
def sum_values_tool(items: List[Dict[str, float]], key: str = "value") -> float:  # noqa: D401
    """Sum numeric field *key* across a list of dictionaries.

    Args:
        items: Iterable of dictionaries each containing a numeric entry under
               *key*.
        key:   Dictionary field whose numeric values should be summed.
               Defaults to ``"value"``.

    Returns:
        The arithmetic sum of the specified field values.
    """

    return sum_values(items, key=key)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 2) -> str:  # noqa: D401
    """Convert a ratio to a percentage string rounded **up**.

    Args:
        numerator:   Numerator of the ratio.
        denominator: Denominator of the ratio.  Must not be zero.
        decimals:    Number of decimal places to display (default ``2``).

    Returns:
        A percentage string, e.g. ``"6.04%"``.
    """

    return calculate_percentage(numerator, denominator, decimals=decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not required for the optimal answer but
# exposed for parity with *tools_augmented.py*).
# ---------------------------------------------------------------------------


@_make_tool
def get_noisy_metric_tool(year: int, metric_name: str) -> float:  # noqa: D401
    """Return a deliberately unrelated financial metric.

    Args:
        year:        Fiscal year to query.
        metric_name: Name of the noisy metric (e.g., ``"operating_margin"``).

    Returns:
        The metric value expressed in millions of USD.
    """

    return get_noisy_metric(year, metric_name)


@_make_tool
def list_available_noisy_metrics_tool(year: int) -> List[str]:  # noqa: D401
    """List which noisy metrics exist for the specified year.

    Args:
        year: Fiscal year to query.

    Returns:
        A list of metric names present in the ``noisy_financials`` table.
    """

    return list_available_noisy_metrics(year)


# ---------------------------------------------------------------------------
# Public export – the sequence of callable tool functions expected by
# ``agent_runner.py``.
# ---------------------------------------------------------------------------

TOOLS = [
    get_gaap_nonoperating_income_tool,
    list_nci_impacts_tool,
    list_nonoperating_adjustments_tool,
    sum_values_tool,
    calculate_percentage_tool,
    get_noisy_metric_tool,
    list_available_noisy_metrics_tool,
]