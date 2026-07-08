from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a list (``TOOLS``) of *@smolagents*-compatible wrappers around the
helper functions defined in ``tools_augmented.py``.  The wrappers add
parse-friendly Google-style docstrings so that *smolagents* can automatically
build the JSON schemas required for function-calling models.
"""

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Domain-specific helper functions (do the *real* work)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_years_for_metric,
    get_state_local_percentage_by_year,
    get_active_healthcare_trend_change,
    compute_rate_delta,
    list_tax_metric_codes,
    get_metric_description,
    get_inactive_healthcare_changes,
    get_random_factoid,
)

# ---------------------------------------------------------------------------
# Smolagents decorator – fall back to a no-op if the package is absent so that
# the module remains importable in static-analysis / type-checking contexts.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover

    def _make_tool(func):  # type: ignore
        """Fallback no-op decorator when *smolagents* is missing."""
        return func

###############################################################################
# CORE TOOLS – **required** to compute the final answer
###############################################################################


@_make_tool
def get_years_for_metric_tool(metric_code: str) -> List[int]:
    """Return all calendar years for which a given *tax metric* is stored.

    Args:
        metric_code: The *code* of the tax metric (for example,
            ``"state_local_after_federal"``).

    Returns:
        A **sorted** list of calendar years (e.g. ``[2001, 2002, 2003]``) for
        which the database contains data for the requested metric.
    """

    return get_years_for_metric(metric_code)


@_make_tool
def get_state_local_percentage_by_year_tool(year: int) -> float:
    """Return the percentage value (e.g. ``3.9``) for the *state and local
    income taxes after federal income tax effects* metric for a specific year.

    Args:
        year: Fiscal year whose percentage value is requested (e.g. ``2002``).

    Returns:
        The metric value expressed as a *percentage* (not a ratio).
    """

    return get_state_local_percentage_by_year(year)


@_make_tool
def get_active_healthcare_trend_change_tool() -> Dict[str, float]:
    """Fetch the **active** health-care cost-trend change record.

    Args:
        None

    Returns:
        A dictionary with the keys:

        * ``old_rate`` – Original trend-rate percentage.
        * ``new_rate`` – New trend-rate percentage after the change.
        * ``effective_year`` – Calendar year in which the change became
          effective.
    """

    return get_active_healthcare_trend_change()


@_make_tool
def compute_rate_delta_tool(old_rate: float, new_rate: float) -> float:
    """Compute the arithmetic difference *new_rate – old_rate*.

    Args:
        old_rate: Original percentage rate (e.g. ``7.5``).
        new_rate: New percentage rate (e.g. ``10``).

    Returns:
        The delta between the two rates, expressed in *percentage points*
        (e.g. ``2.5``).
    """

    return compute_rate_delta(old_rate, new_rate)

###############################################################################
# SUPPLEMENTARY / DISTRACTION TOOLS – *not* required for the optimal plan
###############################################################################


@_make_tool
def list_tax_metric_codes_tool() -> List[str]:
    """List **all** tax-metric codes available in the synthetic database.

    Args:
        None

    Returns:
        Alphabetically sorted list of metric codes (strings).
    """

    return list_tax_metric_codes()


@_make_tool
def get_metric_description_tool(code: str) -> str:
    """Return a human-readable description for a given metric *code*.

    Args:
        code: Metric code whose description is requested.

    Returns:
        Descriptive text explaining the metric.
    """

    return get_metric_description(code)


@_make_tool
def get_inactive_healthcare_changes_tool() -> List[Dict[str, Any]]:
    """Return historical (inactive) health-care trend-rate changes.

    Args:
        None

    Returns:
        A list where each element is a dictionary with keys
        ``old_rate``, ``new_rate`` and ``effective_year``.
    """

    tuples = get_inactive_healthcare_changes()
    return [
        {"old_rate": t[0], "new_rate": t[1], "effective_year": t[2]} for t in tuples
    ]


@_make_tool
def get_random_factoid_tool() -> str:
    """Return a random, irrelevant finance-related factoid.

    Args:
        None

    Returns:
        A factoid string that has no bearing on the main task (added as noise).
    """

    return get_random_factoid()

###############################################################################
# Public list of tool callables – imported by ``agent_runner.py``
###############################################################################

TOOLS = [
    # Core tools
    get_years_for_metric_tool,
    get_state_local_percentage_by_year_tool,
    get_active_healthcare_trend_change_tool,
    compute_rate_delta_tool,
    # Decoys
    list_tax_metric_codes_tool,
    get_metric_description_tool,
    get_inactive_healthcare_changes_tool,
    get_random_factoid_tool,
]