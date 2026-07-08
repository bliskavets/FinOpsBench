from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions contained in *tools_augmented.py* as *smolagents*
Tools **and** patch the `ToolCallingAgent.run` method so its returned
``AgentResult.output`` is always a *string* (the downstream
``agent_runner.py`` calls ``.strip()`` on that value).

The public contract expected by *agent_runner.py* is a single module-level
variable named ``TOOLS`` – a list with **all** wrapped tool callables.
"""

from typing import List, Tuple, Iterable, Any

# ---------------------------------------------------------------------------
# Patch for smolagents – ensure AgentResult.output is a *string*
# ---------------------------------------------------------------------------
# agent_runner.py will unconditionally call ``final_answer.strip()`` where
# ``final_answer`` is ``AgentResult.output``.  If the LLM (or a tool) produces
# a non-string (e.g., an ``int``) that call will raise ``AttributeError``.
#
# We therefore monkey-patch ``ToolCallingAgent.run`` so that – *after* running
# the original logic – it converts ``result.output`` to ``str`` when needed.
# ---------------------------------------------------------------------------

try:
    from smolagents import ToolCallingAgent  # type: ignore

    _orig_run_method = ToolCallingAgent.run  # noqa: W0212

    def _run_with_str_output(self, *args: Any, **kwargs: Any):  # type: ignore[override]
        """Wrapper around the original ``run`` that stringifies the output."""
        result = _orig_run_method(self, *args, **kwargs)
        if not isinstance(result.output, str):
            # Best-effort conversion – fallback to original value on failure.
            try:
                result.output = str(result.output)
            except Exception:  # pragma: no cover – extremely unlikely
                pass
        return result

    # Monkey-patch *once* to avoid multiple wrapper layers when re-imported.
    if getattr(ToolCallingAgent.run, "_is_stringified", False) is False:  # type: ignore[attr-defined]
        _run_with_str_output._is_stringified = True  # type: ignore[attr-defined]
        ToolCallingAgent.run = _run_with_str_output  # type: ignore[method-assign]
except Exception:  # pragma: no cover – smolagents not available at import time
    pass

# ---------------------------------------------------------------------------
# Actual business-logic tools
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # decorator – wraps functions

from tools_augmented import (
    list_commodity_revenues,
    list_route_miles_by_segment,
    sum_numbers,
    millions_to_dollars,
    list_companies,
    get_operating_income,
)

###############################################################################
# Primary (useful) tools
###############################################################################


@_make_tool
def list_commodity_revenues_tool(company_name: str, year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """Return freight revenues (in millions USD) for every commodity group.

    Args:
        company_name: Name of the rail company (e.g., "Union Pacific").
        year: Calendar year of interest (e.g., 2009).

    Returns:
        A list of ``(commodity, revenue_millions)`` tuples.
    """

    return list_commodity_revenues(company_name, year)


@_make_tool
def list_route_miles_by_segment_tool(company_name: str, year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """Return route-mile counts for each operating segment.

    Args:
        company_name: Name of the rail company.
        year: Calendar year of interest.

    Returns:
        A list of ``(segment_name, miles)`` tuples.
    """

    return list_route_miles_by_segment(company_name, year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:  # type: ignore[override]
    """Return the arithmetic sum of a collection of integers.

    Args:
        numbers: JSON array (list) of integers.

    Returns:
        The sum of the supplied integers.
    """

    return sum_numbers(numbers)  # type: ignore[arg-type]


@_make_tool
def millions_to_dollars_tool(amount_millions: int) -> int:  # noqa: D401
    """Convert *millions* of USD to plain USD.

    Args:
        amount_millions: Monetary figure expressed in millions of dollars.

    Returns:
        The same amount converted to plain U.S. dollars.
    """

    return millions_to_dollars(amount_millions)

###############################################################################
# Supplementary / distraction tools
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:  # noqa: D401
    """List all rail companies present in the finance database.

    Returns:
        A list of company names.
    """

    return list_companies()


@_make_tool
def get_operating_income_tool(company_name: str, year: int) -> int:  # noqa: D401
    """Attempt to fetch operating income (*always raises*).

    Args:
        company_name: Name of the rail company.
        year: Calendar year.

    Returns:
        This function never returns normally – it always raises.
    """

    return get_operating_income(company_name, year)


###############################################################################
# Registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_commodity_revenues_tool,
    list_route_miles_by_segment_tool,
    sum_numbers_tool,
    millions_to_dollars_tool,
    list_companies_tool,
    get_operating_income_tool,
]
