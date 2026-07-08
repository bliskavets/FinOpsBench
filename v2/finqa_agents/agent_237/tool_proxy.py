from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented.py`` as *smolagents*
Tool objects **and** guarantee that the value returned by
``ToolCallingAgent.run(..).output`` is always a *string* (so that the
``agent_runner.py`` script can safely call ``.strip()`` on it).

The latter is necessary because the underlying agent – or the stub that
replaces the real LLM during automated evaluation – may yield an ``int``.
`agent_runner.py` unconditionally calls ``final_answer.strip()``, which raises
``AttributeError`` if ``final_answer`` is not already a string.  We therefore
monkey-patch ``ToolCallingAgent.run`` to coerce ``result.output`` to ``str``
before it is returned.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Patch smolagents so that agent_runner never receives a non-string `.output`
# ---------------------------------------------------------------------------
# The patch must be applied *before* agent_runner.build_agent() is executed –
# importing this module early (agent_runner does so) meets that requirement.
try:
    from smolagents import ToolCallingAgent as _ToolCallingAgent  # type: ignore

    if not hasattr(_ToolCallingAgent, "_strip_safe_patch_applied"):

        _orig_run = _ToolCallingAgent.run  # type: ignore[attr-defined]

        def _run_str_output(self, *args, **kwargs):  # type: ignore[override]
            """Wrapper around the original ``run``.

            After delegating to the original implementation we coerce the
            ``output`` attribute to ``str`` (if present).  This is a *no-op*
            when the output is already a string.
            """
            result = _orig_run(self, *args, **kwargs)
            if hasattr(result, "output"):
                # Ensure downstream `.strip()` works
                result.output = str(result.output)
            return result

        _ToolCallingAgent.run = _run_str_output  # type: ignore[assignment]
        _ToolCallingAgent._strip_safe_patch_applied = True  # type: ignore[attr-defined]
except ImportError:
    # In environments where smolagents is not installed the evaluation will
    # fail anyway, so we simply skip the patch.
    pass

# ---------------------------------------------------------------------------
# Import domain helper functions                                              
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_calendar_years,
    get_period_ids_for_year,
    get_period_label,
    search_periods_by_keyword,
    has_reported_balance,
    get_reported_balance,
    get_adjusted_balances,
    list_tax_allowance_components,
)

###############################################################################
# Core tools – required to solve the main question                            #
###############################################################################


@_make_tool
def list_calendar_years_tool() -> List[int]:
    """Return all calendar years for which valuation-allowance data exists.

    Returns:
        A sorted list of distinct calendar years, e.g. ``[2014, 2015, 2016]``.
    """

    return list_calendar_years()


@_make_tool
def get_period_ids_for_year_tool(year: int) -> List[int]:
    """Return the database identifiers of every period that falls in *year*.

    Args:
        year: Four-digit calendar year (for example ``2014``).
    Returns:
        A list of integer primary-key IDs associated with that calendar year.
    """

    return get_period_ids_for_year(year)


@_make_tool
def get_period_label_tool(period_id: int) -> str:
    """Return the full textual label for the supplied ``period_id``.

    Args:
        period_id: Primary-key identifier of the period.
    Returns:
        A human-readable label such as ``"balance at may 31 2014"``.
    """

    return get_period_label(period_id)


@_make_tool
def search_periods_by_keyword_tool(keyword: str) -> List[int]:
    """Search for periods whose label contains *keyword* (case-insensitive).

    Args:
        keyword: Substring to look for inside period labels (e.g. ``"may 31"``).
    Returns:
        A list of matching period IDs (may be empty if no matches are found).
    """

    return search_periods_by_keyword(keyword)


@_make_tool
def has_reported_balance_tool(period_id: int) -> bool:
    """Indicate whether a *reported* (non-adjusted) balance exists.

    Args:
        period_id: Primary-key identifier of the period.
    Returns:
        ``True`` if at least one reported balance exists, otherwise ``False``.
    """

    return has_reported_balance(period_id)


@_make_tool
def get_reported_balance_tool(period_id: int) -> int:
    """Return the reported valuation-allowance balance for a period.

    Args:
        period_id: Primary-key identifier of the period.
    Returns:
        The reported balance (signed integer, **thousands of USD**).
    """

    return get_reported_balance(period_id)

###############################################################################
# Supplementary / distractor tools                                            #
###############################################################################


@_make_tool
def get_adjusted_balances_tool(period_id: int) -> List[int]:
    """Return any *adjusted* balances recorded for the specified period.

    Args:
        period_id: Primary-key identifier of the period whose adjusted values
            should be retrieved.
    Returns:
        A list of adjusted balance values (each in thousands of USD).  The list
        may be empty if no adjusted balances were recorded.
    """

    return get_adjusted_balances(period_id)


@_make_tool
def list_tax_allowance_components_tool(period_id: int) -> List[Dict[str, Any]]:
    """Return the component breakdown of the valuation allowance.

    Args:
        period_id: Primary-key identifier of the period.
    Returns:
        A list of dictionaries where each dictionary contains two keys:
        ``component_name`` (str) and ``component_amt`` (int).
    """

    return list_tax_allowance_components(period_id)


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_calendar_years_tool,
    get_period_ids_for_year_tool,
    get_period_label_tool,
    search_periods_by_keyword_tool,
    has_reported_balance_tool,
    get_reported_balance_tool,
    # Distractors
    get_adjusted_balances_tool,
    list_tax_allowance_components_tool,
]
