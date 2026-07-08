from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the full set of **smolagents** tools that wrap the helper
functions declared in ``tools_augmented.py``.

The ``agent_runner.py`` script expects a module-level variable named
``TOOLS`` containing *decorated* callables (instances of
``smolagents.Tool``).  Each wrapper below is therefore decorated with
``@_make_tool`` and includes a *fully-specified* docstring so that the
`smo lagents` JSON-schema generator can parse the signature without
raising a ``DocstringParsingException``.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # smolagents decorator

# ---------------------------------------------------------------------------
# Domain-specific helper functions                                            
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_fiscal_years,
    list_available_metrics,
    get_year_id,
    get_metric_id,
    fetch_metric_value,
    compute_average,
    # Extras / decoy helpers
    get_interest_income,
    get_tax_rate_adjustment_note,
)

###############################################################################
# Core tools – *required* for the shortest correct reasoning path             #
###############################################################################


@_make_tool
def list_all_fiscal_years_tool() -> List[int]:
    """Return every fiscal year stored in the synthetic finance database.

    Args:
        None
    Returns:
        A list of fiscal years in **descending** order (e.g., ``[2012, 2011, …]``).
    """

    return list_all_fiscal_years()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the names of all metrics present in the database.

    Args:
        None
    Returns:
        A list of metric names (strings) sorted alphabetically.
    """

    return list_available_metrics()


@_make_tool
def get_year_id_tool(year: int) -> int:  # noqa: D401 – simple wrapper
    """Translate a *calendar* ``year`` into its internal primary-key ID.

    Args:
        year: Fiscal/calendar year (e.g., ``2010``).
    Returns:
        Integer ID from the ``fiscal_years`` table corresponding to ``year``.
    """

    return get_year_id(year)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Retrieve the internal ID associated with a metric name.

    Args:
        metric_name: Exact metric name (case-sensitive), e.g., ``"effective_tax_rate"``.
    Returns:
        Integer ID from the ``metrics`` table for the supplied ``metric_name``.
    """

    return get_metric_id(metric_name)


@_make_tool
def fetch_metric_value_tool(year_id: int, metric_id: int) -> float:
    """Fetch the numeric value recorded for a ``(year_id, metric_id)`` pair.

    Args:
        year_id: Primary-key ID of the fiscal year (see :pyfunc:`get_year_id_tool`).
        metric_id: Primary-key ID of the metric (see :pyfunc:`get_metric_id_tool`).
    Returns:
        The stored numeric value as a ``float``.
    """

    return fetch_metric_value(year_id, metric_id)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values* rounded to one decimal place.

    Args:
        values: List of numeric values to average.  Must contain at least one
            element.
    Returns:
        Mean of the supplied values, rounded to **one decimal place**.
    """

    return compute_average(values)

###############################################################################
# Supplementary / distraction tools – **not required** for the optimal plan   #
###############################################################################


@_make_tool
def get_interest_income_tool(year: int) -> float:
    """Return the (random) interest-income figure for the given ``year``.

    Args:
        year: Fiscal/calendar year of interest.
    Returns:
        Interest income in USD millions (**decoy value**).
    """

    return get_interest_income(year)


@_make_tool
def get_tax_rate_adjustment_note_tool(year: int) -> str:
    """Return any adjustment note related to the effective tax rate.

    Args:
        year: Fiscal/calendar year.
    Returns:
        A human-readable note string (always a placeholder – **decoy**).
    """

    return get_tax_rate_adjustment_note(year)


# ---------------------------------------------------------------------------
# Public list consumed by ``agent_runner.py``                                 
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_fiscal_years_tool,
    list_available_metrics_tool,
    get_year_id_tool,
    get_metric_id_tool,
    fetch_metric_value_tool,
    compute_average_tool,
    # Extras / decoys
    get_interest_income_tool,
    get_tax_rate_adjustment_note_tool,
]
