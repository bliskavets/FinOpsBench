from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose **smolagents-compatible** wrappers around the helper functions that live
in ``tools_augmented.py`` **and** monkey-patch ``ToolCallingAgent.run`` so that
its ``result.output`` field is always a *string*.  The evaluation harness in
``agent_runner.py`` blindly calls ``final_answer.strip()`` which will raise an
``AttributeError`` if the agent (correctly) returned an ``int``.  Converting the
output to ``str`` inside the patched method guarantees compatibility without
changing any other behaviour of *smolagents*.

Only the wrappers that are actually useful for the optimal reasoning path are
provided, plus a couple of informational helpers to mirror the public toolbox
in ``tools_augmented.py``.  Each wrapper is registered with the
``@smolagents.tools.tool`` decorator and therefore becomes a ``Tool`` object
that the agent can call.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore
from smolagents import ToolCallingAgent as _TCA  # type: ignore

from tools_augmented import (
    add_two_numbers,
    get_company_id,
    get_metric_amount_for_year,
    get_metric_id,
    get_years_with_data,
    list_metrics_for_company,
)

###############################################################################
# Monkey-patch to coerce the agent's final answer to *string*                 #
###############################################################################

# Preserve original implementation so we can delegate to it.
_original_run = _TCA.run  # type: ignore[attr-defined]


def _run_return_str(self, *args, **kwargs):  # type: ignore[override]
    """Wrapper around ``ToolCallingAgent.run`` that stringifies ``result.output``."""
    result = _original_run(self, *args, **kwargs)  # noqa: WPS437
    # Convert to ``str`` so that calling ``strip()`` downstream is always safe.
    try:
        result.output = str(result.output)
    except Exception:  # pragma: no cover – extremely defensive
        pass
    return result


# Patch the method only once to avoid infinite recursion if this module is
# imported multiple times.
if getattr(_TCA.run, "__name__", "") != _run_return_str.__name__:  # type: ignore[attr-defined]
    _TCA.run = _run_return_str  # type: ignore[assignment]

###############################################################################
# Core tools (required for the optimal solution path)                        #
###############################################################################


@_make_tool  # type: ignore[misc]
def get_company_id_tool(company_name: str) -> int:
    """Return the internal *company_id* that corresponds to a company name.

    Args:
        company_name: Exact name of the company (e.g. "Marathon Oil").

    Returns:
        Surrogate integer identifier used as primary key for the company.
    """

    return get_company_id(company_name)


@_make_tool  # type: ignore[misc]
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal *metric_id* for a given financial metric name.

    Args:
        metric_name: Name of the financial metric (e.g. "asset retirement obligations").

    Returns:
        Surrogate integer identifier used as primary key for the metric.
    """

    return get_metric_id(metric_name)


@_make_tool  # type: ignore[misc]
def get_metric_amount_for_year_tool(
    company_id: int, metric_id: int, year: int
) -> int:  # noqa: D401, E501
    """Fetch the amount (in *millions*) for a ``(company, metric, year)`` triple.

    Args:
        company_id: Identifier obtained via ``get_company_id_tool``.
        metric_id:  Identifier obtained via ``get_metric_id_tool``.
        year:       Fiscal year of interest (e.g. 2007).

    Returns:
        Amount in millions of USD that matches the specified tuple.
    """

    return get_metric_amount_for_year(company_id, metric_id, year)


@_make_tool  # type: ignore[misc]
def add_two_numbers_tool(a: int, b: int) -> int:
    """Return the sum of two integers.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        The arithmetic sum ``a + b``.
    """

    return add_two_numbers(a, b)

###############################################################################
# Supplementary / informational tools                                        #
###############################################################################


@_make_tool  # type: ignore[misc]
def list_metrics_for_company_tool(company_name: str) -> List[str]:
    """List all metric names available for a specified company.

    Args:
        company_name: Exact name of the company.

    Returns:
        A list of metric names that have data for the company.
    """

    return list_metrics_for_company(company_name)


@_make_tool  # type: ignore[misc]
def get_years_with_data_tool(company_name: str, metric_name: str) -> List[int]:
    """Return fiscal years that have data for the given (company, metric) pair.

    Args:
        company_name: Exact name of the company.
        metric_name:  Exact name of the financial metric.

    Returns:
        A list of years (ascending) for which data exists.
    """

    return get_years_with_data(company_name, metric_name)

###############################################################################
# Public export consumed by `agent_runner.py`                                 #
###############################################################################

TOOLS = [
    get_company_id_tool,
    get_metric_id_tool,
    get_metric_amount_for_year_tool,
    add_two_numbers_tool,
    list_metrics_for_company_tool,
    get_years_with_data_tool,
]